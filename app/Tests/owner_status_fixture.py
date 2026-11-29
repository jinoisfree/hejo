"""AT-PF-17: a loopback gate that answers every owner/picture write with one HTTP status."""
import asyncio
import json
from pathlib import Path
import secrets
import sys
import tempfile
import uuid
from aiohttp import web

STATUSES = (404, 405, 400, 401, 500)


async def run(binary, status):
    token = secrets.token_urlsafe(32)
    seen = []

    async def socket(request):
        ws = web.WebSocketResponse(); await ws.prepare(request)
        hello = await ws.receive_json(); assert hello["pair_code"] == "test_code-12"
        await ws.send_json({"v": 1, "type": "welcome", "device_id": str(uuid.uuid4()), "token": token, "gate_version": "test",
                            "head_seq": 0, "employees": [{"id": "alpha", "name": "Test alpha", "aliases": []}]})
        await ws.send_json({"v": 1, "type": "sync_done", "ref": "hello", "through": 0, "more": False, "head_seq": 0})
        try:
            async for message in ws:
                if message.type == web.WSMsgType.TEXT and json.loads(message.data)["type"] == "sync":
                    await ws.send_json({"v": 1, "type": "sync_done", "ref": json.loads(message.data)["id"], "through": 0, "more": False, "head_seq": 0})
        finally:
            pass
        return ws

    async def refuse(request):
        assert request.headers.get("Authorization") == "Bearer " + token
        seen.append((request.method, request.path))
        return web.Response(status=status, text="refused")

    app = web.Application(); app.router.add_get("/v1/ws", socket)
    app.router.add_route("PUT", "/v1/owner", refuse)
    app.router.add_route("*", "/v1/pictures/{kind}/{id}", refuse)
    runner = web.AppRunner(app, access_log=None); await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0); await site.start()
    try:
        with tempfile.TemporaryDirectory(prefix="hejo-owner-status-") as directory:
            process = await asyncio.create_subprocess_exec(
                str(binary), "--owner-status", directory, f"ws://127.0.0.1:{site._server.sockets[0].getsockname()[1]}", str(status),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            output, _ = await asyncio.wait_for(process.communicate(), 30)
            print(output.decode(), end="")
            assert process.returncode == 0, output.decode()[-3000:]
    finally:
        await runner.cleanup()
    assert seen == [("PUT", "/v1/owner"), ("PUT", "/v1/pictures/owner/owner"), ("DELETE", "/v1/pictures/owner/owner"),
                    ("PUT", "/v1/pictures/employee/alpha")], seen


async def main():
    binary = Path(sys.argv[1]).resolve()
    for status in STATUSES:
        await run(binary, status)
    print("AT-PF-17 owner write refusals PASS")


asyncio.run(main())
