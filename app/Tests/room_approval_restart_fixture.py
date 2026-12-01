"""Crash a real gate between the two journal writes of a workshop choice."""

import asyncio
import json
import os
from pathlib import Path
import signal
import sys
from tempfile import TemporaryDirectory


def read_rows(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_bytes().splitlines(keepends=True) if line.endswith(b"\n")]


def journal_rows(fixture):
    return [row for path in sorted((fixture / "server/shared/hejo/journal").glob("*.jsonl")) for row in read_rows(path)]


async def serve(fixture, port, pause):
    from gate import register
    from gate.room_request_flow import META
    from gate.tests.test_room_request_routes import RoutesService, start_gate
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest

    register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    service = RoutesService(())
    gate = await start_gate(service, manual=False, port=port)
    append, click, dispatch = gate.journal.append, gate.click, service.dispatch

    def record(kind, **data):
        with (fixture / "events.jsonl").open("a") as events:
            events.write(json.dumps({"kind": kind, **data}) + "\n")
            events.flush()
            os.fsync(events.fileno())

    async def stop_before_close(frame, internal=None):
        if pause and frame["type"] == "state" and frame["reply_state"] == "closed":
            source = gate.journal.message(frame["msg_id"])["_meta"][META]
            if "choose_workshop" in source["answers"].values():
                latest = gate.room_requests._latest(source["state"]["request"]["id"])
                assert latest["question"] != frame["msg_id"]
                (fixture / "at-boundary").touch()
                await asyncio.Event().wait()
        return await append(frame, internal)

    async def record_click(frame, connection):
        await click(frame, connection)
        record("click", question=frame["msg_id"], button=frame["button_id"])

    async def record_dispatch(key, effect, operation, **kwargs):
        record("effect", effect=effect.value, request=operation.request.id)
        return await dispatch(key, effect, operation, **kwargs)

    gate.journal.append = stop_before_close
    gate.click = record_click
    service.dispatch = record_dispatch
    print(json.dumps({"port": gate.server.port, "code": gate.auth.pair_code()}), flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await gate.disconnect()


async def run(binary, fixture):
    from gate.room_request_flow import META
    from gate.tests.test_room_request_routes import EXECUTE, PREPARE, RUN, SUBMIT
    from gate.tests.test_room_request_flow import until
    from hermes_cli.profiles import create_profile

    for employee in ("alpha", "beta"):
        create_profile(employee, no_alias=True, no_skills=True)
    processes = []

    async def start(port=0, pause=False):
        child = await asyncio.create_subprocess_exec(
            sys.executable, __file__, "--serve", str(fixture), str(port), str(int(pause)),
            stdout=asyncio.subprocess.PIPE,
        )
        processes.append(child)
        ready = await asyncio.wait_for(child.stdout.readline(), 12)
        assert ready, "isolated gate failed to start"
        return child, json.loads(ready)

    async def kill(child):
        child.kill()
        assert await child.wait() == -signal.SIGKILL

    async def milestone(name):
        async with asyncio.timeout(25):
            while not (fixture / name).exists():
                assert app.returncode is None, f"AppKit exited before {name}"
                await asyncio.sleep(0.01)

    def acknowledge(name):
        (fixture / (name + "-checked")).touch()

    def effects():
        return [(row["effect"], row["request"]) for row in read_rows(fixture / "events.jsonl") if row["kind"] == "effect"]

    def clicks(question):
        return [row["button"] for row in read_rows(fixture / "events.jsonl")
                if row["kind"] == "click" and row["question"] == question]

    def prompts(rows, request):
        return [row for row in rows if row.get("buttons")
                and row["_meta"][META]["state"]["request"]["id"] == request["msg_id"]]

    try:
        child, endpoint = await start(pause=True)
        port = endpoint["port"]
        app = await asyncio.create_subprocess_exec(
            str(binary), "--room-approval-network", str(fixture),
            f"127.0.0.1:{port}", endpoint["code"], "repeat-restart",
        )
        processes.append(app)
        for step in ("before-first", "after-first", "before-second", "after-second", "before-repeat-choice"):
            await milestone(step)
            acknowledge(step)
        await milestone("at-boundary")
        await kill(child)
        before = journal_rows(fixture)
        first, other, repeat = [row for row in before if row.get("role") == "owner"]
        choice, new = prompts(before, repeat)
        unrelated, = prompts(before, other)
        assert (choice["room"], choice["thread"]) == (new["room"], new["thread"]) == (repeat["room"], repeat["thread"])
        assert unrelated["room"] == choice["room"] and unrelated["thread"] != choice["thread"]
        prior = [(PREPARE.value, first["msg_id"]), (EXECUTE.value, first["msg_id"])]
        assert effects() == prior and new["seq"] == before[-1]["seq"]
        print("REQ12B_BOUNDARY sigkill=1 workshop-before-approval=0", flush=True)

        await milestone("first-disconnect")
        child, _ = await start(port=port)
        acknowledge("first-disconnect")
        await milestone("stale-clicks")
        closed = journal_rows(fixture)
        expected = {"v": 1, "seq": before[-1]["seq"] + 1, "type": "state", "room": repeat["room"],
                    "msg_id": choice["msg_id"], "reply_state": "closed"}
        assert closed == [*before, expected]
        stale_buttons = [button["id"] for button in choice["buttons"] if button["label"] in ("상시 도구 제작", "승인")]
        await until(lambda: len(clicks(choice["msg_id"])) == 2)
        assert set(clicks(choice["msg_id"])) == set(stale_buttons)
        assert effects() == prior and journal_rows(fixture) == closed
        print("REQ12B_REPLAY active=1 stale-clicks=2 stale-effects=0 other-unchanged=1", flush=True)
        await kill(child)
        acknowledge("stale-clicks")

        await milestone("second-disconnect")
        child, _ = await start(port=port)
        assert journal_rows(fixture) == closed and effects() == prior
        print("REQ12B_REPLAY repeat-recovery-writes=0 repeat-recovery-effects=0", flush=True)
        acknowledge("second-disconnect")
        await milestone("before-workshop-approval")
        assert effects() == prior
        acknowledge("before-workshop-approval")
        await milestone("after-repeat-approval")
        # The app keeps one click per question in flight, so its second immediate click never leaves the app.
        await until(lambda: len(clicks(new["msg_id"])) == 1)
        assert effects() == [*prior, (SUBMIT.value, repeat["msg_id"])]
        after = journal_rows(fixture)
        start_approval = prompts(after, repeat)[-1]
        assert (start_approval["room"], start_approval["thread"]) == (repeat["room"], repeat["thread"])
        assert start_approval["_meta"][META]["state"]["phase"] == "awaiting_start_approval"
        assert not any(row.get("msg_id") == unrelated["msg_id"] for row in after[len(closed):])
        assert not any(effect == RUN.value for effect, _ in effects())
        print("REQ12B_REPLAY new-clicks=1 workshop-submissions=1 original-runs=0", flush=True)
        acknowledge("after-repeat-approval")
        assert await asyncio.wait_for(app.wait(), 12) == 0
    finally:
        for process in reversed(processes):
            if process.returncode is None:
                process.kill()
            await process.wait()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    if sys.argv[1] == "--serve":
        asyncio.run(serve(Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == "1"))
    else:
        with TemporaryDirectory(prefix="hejo-approval-restart.", dir="/tmp") as directory:
            fixture = Path(directory)
            os.environ["HERMES_HOME"] = str(fixture / "server")
            os.environ["HEJO_ALLOWED_USERS"] = "owner"
            asyncio.run(run(Path(sys.argv[1]).resolve(), fixture))
