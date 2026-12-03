"""Exercise the AppKit composer, authenticated pictures and real gate ingress on loopback."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile

import struct
import zlib


def picture(red):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes([0, red, 0, 0]))) + chunk(b"IEND", b""))


async def exercise(root, binary):
    os.environ.update(HERMES_HOME=str(root / "server"), HEJO_ALLOWED_USERS="owner")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from hermes_cli.profiles import create_profile
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest
    from gateway.config import PlatformConfig
    from gate import register
    from gate.adapter import HejoAdapter
    from gate.tests.support import use_fixture_ingress

    labels = dict(zip(("alpha", "beta", "gamma", "delta", "epsilon", "default"), "ABCDEF"))
    (root / "app").mkdir()
    for i, identifier in enumerate(labels):
        profile = (root / "server" if identifier == "default" else
                   create_profile(identifier, no_alias=True, no_skills=True))
        assets = profile / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        (assets / "avatar.png").write_bytes(picture(32 * (i + 1)))
        (root / "app" / ("직원 " + labels[identifier] + ".png")).write_bytes(picture(32 * (i + 1)))
    register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
    gate = HejoAdapter(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
    employees = gate.employees
    unavailable = set()
    gate.employees = lambda: [dict(row, name="직원 " + labels[row["id"]], aliases=[labels[row["id"]]])
                              for row in employees() if row["id"] not in unavailable]
    frames, deliveries, rejected = [], [], []
    denied = []
    receive = gate.receive

    async def record(frame, conn):
        if frame["text"] == "@직원 A 복구":
            rejected.append(frame["text"])
            await gate.server.error("journal_write_failed", frame["client_msg_id"], conn)
            return
        if frame["text"] in ("@직원 A local", "@직원 A gate"):
            denied.append((frame["text"], frame["employee"], frame.get("targeted")))
            assert frame["employee"] == "alpha" and frame.get("targeted") is True
            await receive(frame, conn)
            return
        frames.append(dict(frame))
        await receive(frame, conn)

    async def handle(event):
        deliveries.append((event.source.profile, event.text, event.source.thread_id, len(event.media_urls)))
        await gate.send(event.source.chat_id, "답", metadata={"hermes_profile": event.source.profile,
                                                            "thread_id": event.source.thread_id})

    gate.receive = record
    gate.set_message_handler(handle)
    use_fixture_ingress(gate)
    assert await gate.connect()
    stage = gate.files.stage

    async def delayed_stage(employee, name, chunks):
        info = await stage(employee, name, chunks)
        if name in ("local.txt", "gate.txt"):
            assert employee == "alpha"
            scenario = Path(name).stem
            (root / "app" / (scenario + ".waiting")).touch()
            async with asyncio.timeout(8):
                while not (root / "app" / (scenario + ".release")).exists():
                    await asyncio.sleep(0.01)
            if scenario == "gate":
                unavailable.add("alpha")
        return info

    gate.files.stage = delayed_stage
    try:
        process = await asyncio.create_subprocess_exec(str(binary), "--composer-faces", str(root / "app"),
                                                       f"127.0.0.1:{gate.server.port}", gate.auth.pair_code())
        try:
            assert await asyncio.wait_for(process.wait(), 60) == 0
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()
        expected = [("alpha", "질문"), ("alpha", "face @B"), ("beta", "재선택"), ("alpha", ""),
                    ("alpha", "@직원 A 질문"), ("alpha", "@직원 A 질문"), ("beta", "@직원 B 질문"),
                    ("beta", "@직원 B 질문"), ("beta", "@직원 B 재선택"), ("alpha", "@직원 A")]
        posts = [row for row in gate.journal.records if row["type"] == "message" and row["role"] == "owner"]
        assert len(frames) == len(posts) == len(deliveries) == len(expected)
        assert denied == [("@직원 A gate", "alpha", True)], denied
        assert rejected == ["@직원 A 복구"]
        room, = gate.journal.rooms
        for i, ((who, text), frame, post, delivery) in enumerate(zip(expected, frames, posts, deliveries)):
            assert frame["text"] == post["text"] == text
            assert frame["thread"] == post["thread"] == delivery[2]
            assert frame.get("room", frame.get("employee")) == (who if i < 4 else room)
            assert bool(frame.get("targeted")) == (i in (4, 8, 9))
            assert delivery[0] == who
            attached = i in (3, 9)
            assert len(frame["files"]) == len(post["files"]) == int(attached)
            assert delivery[1] == text and delivery[3] == int(attached), (i, delivery)
        print("PASS delayed uploads: local sends=0; gate targeted rejection=1; extra posts and deliveries=0")
        print("PASS 10 sends: frame, journal, handler, thread, attachments")
    finally:
        await gate.cancel_background_tasks()
        await gate.disconnect()
        from gateway.status import flush_runtime_status_async
        assert await flush_runtime_status_async()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        asyncio.run(exercise(Path(directory), Path(sys.argv[1]).resolve()))
