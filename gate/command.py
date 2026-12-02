"""Child-process rules shared by every command the gate runs for team-kit and the workshop.

One module runs them all: the read commands (deadlines, shelf, room catalog) and the room request
CLI. A child gets its own session so the whole group can be reaped, its stdout is bounded, and a
cancelled or timed-out run never leaves a process or a pipe behind.
"""
import asyncio
import json
import os
import signal
from socket import SHUT_WR


class OutputLimitExceeded(ValueError):
    """The command wrote more than the caller allows."""


OutputTooLarge = OutputLimitExceeded


class _Output(asyncio.SubprocessProtocol):
    def __init__(self, max_output):
        self.limit = max_output
        self.data = bytearray()
        self.ready = asyncio.get_running_loop().create_future()
        self.closed = asyncio.Event()

    def pipe_data_received(self, fd, data):
        if self.ready.done():
            return
        if len(self.data) + len(data) > self.limit:
            self.ready.set_result(OutputLimitExceeded())
        else:
            self.data.extend(data)

    def pipe_connection_lost(self, fd, exc):
        if fd == 1 and exc is not None and not self.ready.done():
            self.ready.set_result(exc)

    def connection_lost(self, exc):
        self.closed.set()
        if not self.ready.done():
            self.ready.set_result(exc)


def _signal_group(transport, sig):
    try:
        os.killpg(transport.get_pid(), sig)
    except ProcessLookupError:
        return False
    return True


async def _reap(transport, output):
    # A helper can outlive the group leader and keep stdout open.
    if _signal_group(transport, signal.SIGTERM):
        await asyncio.sleep(.2)
        _signal_group(transport, signal.SIGKILL)
    transport.close()
    try:
        async with asyncio.timeout(.2):
            await output.closed.wait()
    except TimeoutError:
        # The event loop still owns the already-closed transport and child watcher.
        pass


async def capture(argv, *, env, timeout, max_output, input_bytes=None, child_socket=None,
                  exchange=None):
    transport = None
    completed = False
    output = _Output(max_output)

    async def spawn():
        try:
            return await asyncio.get_running_loop().subprocess_exec(
                lambda: output, *argv,
                stdin=asyncio.subprocess.PIPE if input_bytes is not None else asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env=env,
                start_new_session=True, pass_fds=() if child_socket is None else (child_socket.fileno(),),
            )
        finally:
            if child_socket is not None:
                child_socket.close()

    try:
        async with asyncio.timeout(timeout):
            spawning = asyncio.create_task(spawn())
            try:
                transport, _ = await asyncio.shield(spawning)
            except asyncio.CancelledError:
                transport, _ = await spawning
                raise
            stdin = transport.get_pipe_transport(0)
            if stdin is not None:
                # Closing flushes stdin while the protocol reads stdout.
                stdin.write(input_bytes)
                stdin.close()
            if exchange is not None:
                await exchange()
            error = await output.ready
            if error is not None:
                raise error
        completed = True
        return transport.get_returncode(), bytes(output.data)
    finally:
        if transport is not None:
            if completed:
                transport.close()
            else:
                cleanup = asyncio.create_task(_reap(transport, output))
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    await cleanup
                    raise


async def run(executable, arguments, *, home, timeout, limit):
    """Run the executable with no stdin, bounded output and a time limit; always reap the child."""
    return await capture(
        (str(executable), *arguments), timeout=timeout, max_output=limit,
        env={**os.environ, 'HERMES_HOME': str(home), 'HERMES_DISABLE_LAZY_INSTALLS': '1',
             'PYTHONDONTWRITEBYTECODE': '1'})


async def exchange_authority(parent, payload, proof, *, limit):
    """The parent end of a per-call authority channel shared by the room request CLI and the room catalog CLI.

    The child echoes the exact bytes it read from stdin, then closes its write side. Only when those bytes equal
    `payload` and nothing more follows does the parent send the one proof document (`proof()` is called last, so
    it is built after the child has proved it read the same request) and half-close. A mismatch raises OSError.
    """
    loop = asyncio.get_running_loop()
    offset = 0
    while offset < len(payload):
        block = await loop.sock_recv(parent, len(payload) - offset)
        if not block or block != payload[offset:offset + len(block)]:
            raise OSError("authority request did not match the call")
        offset += len(block)
    if await loop.sock_recv(parent, 1):
        raise OSError("authority channel accepts one request")
    wire = json.dumps(proof(), ensure_ascii=False).encode("utf-8")
    if len(wire) > limit:
        raise OSError("authority exceeds byte limit")
    await loop.sock_sendall(parent, wire)
    parent.shutdown(SHUT_WR)
