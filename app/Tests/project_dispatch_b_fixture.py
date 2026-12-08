"""AC-PD-03D·03E·03F (B 화면): actual AppKit client + actual gate, isolated temporary home only.

Stand-ins (대역, evidence level 2): a fake `bin/hermes-shelf` executable prints invented skill and tool lists, and a
fake brain service returns an invented model document. The gate, the wire and the app are real (level 3).
Usage: python project_dispatch_b_fixture.py <app-tests binary> [capture directory]
"""
import asyncio
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

MODEL = {"provider": "fake-provider", "model": "fake-model-1", "effort": "high"}
CHIEF = {"provider": "fake-provider", "model": "fake-model-chief", "effort": "medium"}
# The longest values the wire allows (agent_brain: model 180, effort 32).
LONG = {"provider": "fake-provider", "model": "W" * 180, "effort": "W" * 32}
TEXT = {"easy": True, "what": "설명", "when": "필요할 때요."}
SHELF = {
    "version": 1,
    "cells": [{"id": "cell-a", "kind": "pack", "title": "가짜 칸 A", **TEXT, "tools": ["tool-a"], "toolsets": []},
              {"id": "cell-b", "kind": "pack", "title": "가짜 칸 B", **TEXT, "tools": ["tool-b"], "toolsets": []}],
    "tools": [{"id": "tool-a", "cell": "cell-a", "title": "가짜 도구 A", **TEXT},
              {"id": "tool-b", "cell": "cell-b", "title": "가짜 도구 B", **TEXT}],
    "toolsets": [{"id": "core-a", "title": "가짜 기본 도구 A", **TEXT}],
    "guidebooks": [{"id": "skill-a", "origin": "shelf", "title": "가짜 스킬 A", **TEXT},
                   {"id": "skill-b", "origin": "staff", "title": "가짜 스킬 B", **TEXT}],
    "employees": [{"id": "alpha", "access": ["cell-a"], "guidebooks": ["skill-a"], "tools": ["tool-a"], "toolsets": ["core-a"]},
                  {"id": "beta", "access": ["cell-b"], "guidebooks": ["skill-b"], "tools": ["tool-b"], "toolsets": []}],
}


class FakeBrains:
    """Stands in for the provisioner's read-only snapshot. It has no write method at all."""
    def __init__(self, home):
        self.calls = 0
        self.home = home

    def snapshot(self):
        self.calls += 1
        chief = LONG if (self.home / "brains-long").exists() else CHIEF
        return {"can_create": False, "models": [MODEL, CHIEF, LONG],
                "agents": [{"id": "alpha", "revision": "1", "brain": MODEL},
                           {"id": "beta", "revision": "1", "brain": None},
                           {"id": "gamma", "revision": "1", "brain": LONG},
                           {"id": "default", "revision": "1", "brain": chief}]}


def write_shelf(home):
    path = home / "bin/hermes-shelf"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (f"#!{sys.executable}\nimport json,os,sys\nfrom pathlib import Path\n"
            "mode=Path(os.environ['HERMES_HOME'],'shelf-mode')\nmode=mode.read_text() if mode.exists() else ''\n"
            "if mode=='exit': sys.exit(3)\nif mode=='badjson': print('{not json'); sys.exit(0)\n"
            f"print({json.dumps(json.dumps(SHELF, ensure_ascii=False))})\n")
    path.write_text(body)
    path.chmod(0o700)


def tree(root):
    """Hashes of the access and shelf files the app must never change (출입증·선반)."""
    rows = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rows[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rows


async def run_app(binary, gate, app_home, server_home, output, mode):
    process = await asyncio.create_subprocess_exec(
        binary, "--pd-b-network", app_home, f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(),
        str(server_home), output, mode, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(process.communicate(), 180)
    except BaseException:
        process.kill()
        await process.wait()
        raise
    text = out.decode()
    sys.stdout.write(text)
    assert process.returncode == 0, (mode, process.returncode)
    return text


async def other_connection(gate, server_home):
    """A second, real paired connection. When the app asks (a request file), it renames the app's room."""
    from aiohttp import ClientSession
    request = server_home / "rename-request"
    while not request.exists():
        await asyncio.sleep(0.05)
    request.unlink()
    async with ClientSession(trust_env=False) as session:
        ws = await session.ws_connect(f"http://127.0.0.1:{gate.server.port}/v1/ws")
        await ws.send_json({"v": 1, "type": "hello", "device_name": "fake other device", "app_version": "fixture",
                            "pair_code": gate.auth.pair_code(), "features": ["rooms"]})
        while (await ws.receive_json(timeout=5))["type"] != "sync_done":
            pass
        room = next(iter(gate.journal.rooms.values()))
        await ws.send_json({"v": 1, "type": "room_save", "id": room["id"], "title": "다른 연결 이름",
                            "description": room["description"], "members": room["members"], "lead": room["lead"]})
        while (await ws.receive_json(timeout=5))["type"] != "room":
            pass


async def main():
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    binary = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory(prefix="hejo-pdb-") as directory:
        output = str(Path(sys.argv[2]).resolve()) if len(sys.argv) > 2 else str(Path(directory) / "captures")
        server_home = Path(directory) / "server"
        os.environ["HERMES_HOME"] = str(server_home)
        os.environ["HEJO_ALLOWED_USERS"] = "owner"
        from hermes_cli.profiles import create_profile
        for name in ["alpha", "beta"]:
            create_profile(name, no_alias=True, no_skills=True)
        write_shelf(server_home)
        # Access passes and the owner's workshop shelf: invented files that must stay byte-identical.
        (server_home / "owner/workshop").mkdir(parents=True)
        (server_home / "owner/team.yaml").write_text("employees:\n  alpha:\n    access: [cell-a]\n  beta:\n    access: [cell-b]\n")
        (server_home / "owner/workshop/skill-a.md").write_text("가짜 공방 스킬\n")
        guarded = {"owner": tree(server_home / "owner"), "bin": tree(server_home / "bin")}

        from gate import register
        from hermes_cli.plugins import PluginContext, PluginManager
        from hermes_cli.plugins_manifest import PluginManifest
        register(PluginContext(PluginManifest(name="hejo", kind="platform", source="user"), PluginManager()))
        from gate.adapter import HejoAdapter
        from gateway.config import PlatformConfig, GatewayConfig
        from gateway.authz_mixin import GatewayAuthorizationMixin
        gate = HejoAdapter(PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0}))
        gate.employees = lambda: [dict(id=i, name=n, aliases=[], avatar=None)
                                  for i, n in [("alpha", "가짜 직원 A"), ("beta", "가짜 직원 B"), ("gamma", "가짜 직원 C"),
                                              ("default", "가짜 실장")]]
        turns = []

        class Runner(GatewayAuthorizationMixin):
            def __init__(self):
                self.config = GatewayConfig()
                self.adapters = {gate.platform: gate}

            async def handle(self, event):
                assert self._is_user_authorized(event.source)
                turns.append(dict(profile=event.source.profile, chat=event.source.chat_id,
                                  channel_context=event.channel_context, text=event.text))
                await gate.send(event.source.chat_id, "가짜 답 " + str(len(turns)),
                                metadata={"hermes_profile": event.source.profile, "thread_id": event.source.thread_id})

        gate.set_message_handler(Runner().handle)
        assert await gate.connect()
        try:
            brains = FakeBrains(server_home)
            gate.server.agent_management.service = brains
            other = asyncio.create_task(other_connection(gate, server_home))
            text = await run_app(binary, gate, str(Path(directory) / "app-brains"), server_home, output, "brains")
            await asyncio.wait_for(other, 5)
            assert "PDB_NETWORK_PASS brains" in text
            assert brains.calls >= 1
            # 03E: nothing the app did changed access passes or shelves (the parked/mode files are test controls).
            assert {"owner": tree(server_home / "owner"), "bin": tree(server_home / "bin")} == guarded
            # 03F: only the create, the other connection's rename, the valid save and the emptied save reached the journal.
            rooms = [r for r in gate.journal.records if r["type"] == "room"]
            assert len(rooms) == 4, [r["room"] for r in rooms]
            assert rooms[1]["room"]["title"] == "다른 연결 이름" and rooms[1]["room"]["description"] == ""
            room_turns = [t for t in turns if t["chat"].startswith("room:")]
            assert len(room_turns) == 2, turns
            assert room_turns[0]["channel_context"] == "[방 역할]\n가짜 지침: 결과는 표로 정리", room_turns[0]
            assert room_turns[1]["channel_context"] is None or "[방 역할]" not in room_turns[1]["channel_context"], room_turns[1]
            assert "[방 역할]" not in room_turns[1]["text"]
            print("PDB_03F_CONTEXT first=" + json.dumps(room_turns[0]["channel_context"], ensure_ascii=False)
                  + " second=" + json.dumps(room_turns[1]["channel_context"], ensure_ascii=False))
            print("PDB_03F_ROOM_RECORDS", len(rooms))

            gate.server.agent_management.service = None
            text = await run_app(binary, gate, str(Path(directory) / "app-nobrains"), server_home, output, "nobrains")
            assert "PDB_NETWORK_PASS nobrains" in text
            print("PROJECT_DISPATCH_B_FIXTURE_PASS")
        finally:
            await gate.cancel_background_tasks()
            await gate.disconnect()
            from gateway.status import flush_runtime_status_async
            assert await flush_runtime_status_async()


if __name__ == "__main__":
    asyncio.run(main())
