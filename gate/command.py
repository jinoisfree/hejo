"""Child-process rules shared by the read commands the gate runs for team-kit (deadlines, shelf)."""
import asyncio
import os


class OutputTooLarge(Exception):
    """The command wrote more than the caller allows."""


async def run(executable, arguments, *, home, timeout, limit):
    """Run `executable arguments` with no stdin, bounded output and a time limit; always reap the child."""
    proc = None
    try:
        async with asyncio.timeout(timeout):
            spawning = asyncio.create_task(asyncio.create_subprocess_exec(
                str(executable), *arguments, stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                env={**os.environ, 'HERMES_HOME': str(home), 'HERMES_DISABLE_LAZY_INSTALLS': '1',
                     'PYTHONDONTWRITEBYTECODE': '1'}))
            try:
                proc = await asyncio.shield(spawning)
            except asyncio.CancelledError:
                proc = await spawning
                raise
            output = bytearray()
            while part := await proc.stdout.read(65536):
                output.extend(part)
                if len(output) > limit: raise OutputTooLarge
            await proc.wait()
        return proc.returncode, bytes(output)
    finally:
        if proc is not None:
            cleanup = asyncio.create_task(_reap(proc))
            try: await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                await cleanup
                raise


async def _reap(proc):
    # Drain the pipe as well as wait: a full stdout pipe otherwise prevents
    # asyncio's subprocess transport from completing even after kill.
    async def drain_and_wait():
        while await proc.stdout.read(65536):
            pass
        await proc.wait()
    if proc.returncode is None:
        try: proc.terminate()
        except ProcessLookupError: pass
    try: await asyncio.wait_for(drain_and_wait(), .2)
    except TimeoutError:
        try: proc.kill()
        except ProcessLookupError: pass
        await drain_and_wait()
