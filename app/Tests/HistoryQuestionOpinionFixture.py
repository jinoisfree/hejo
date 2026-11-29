"""Real AppKit opinion editor against a local gate, with interrupted delivery and acknowledgement paths."""

import asyncio
import json
import os
from pathlib import Path
import uuid

from aiohttp import web
import pytest

from gate.server import Connection
from gate.tests.support import airport, gate, pytest_sessionfinish, registered, runner, wait_for_turns


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario", ["negotiated", "legacy-welcome", "delivery-failed"])
async def test_question_opinion_appkit(gate, runner, tmp_path, monkeypatch, scenario):
    monkeypatch.setenv("HEJO_ALLOWED_USERS", "owner")
    thread = str(uuid.uuid4())
    question = "같은 검토 요청입니다. 의견을 적어 주세요."
    evidence = Path(os.environ.get("QUESTION_OPINION_EVIDENCE", ".build/question-opinion/acceptance")).resolve()
    legacy = scenario == "legacy-welcome"
    delivery_failed = scenario == "delivery-failed"
    if scenario != "negotiated":
        evidence = evidence / scenario
    evidence.mkdir(parents=True, exist_ok=True)

    async def post(*, explicit=False):
        metadata = {"thread_id": thread, "hejo_reply_state": "asked"}
        if explicit:
            metadata["hejo_buttons"] = [{"label": ":pencil: 의견", "style": "default"}]
        result = await gate.send("alpha", question, metadata=metadata)
        assert result.success
        return result.message_id

    first, second = await post(), await post(explicit=True)
    clicks = []
    click = gate.click
    ack = gate._ack_click
    deliver = gate._reply_event
    dropped = False

    async def observe_click(frame, conn):
        clicks.append((frame["msg_id"], frame.get("client_msg_id"), frame.get("text")))
        await click(frame, conn)

    async def lose_first_ack(conn, *args):
        nonlocal dropped
        if not dropped:
            dropped = True
            await conn.close()
        else:
            await ack(conn, *args)

    async def interrupt_delivery(question, text, event_id, raw, conn, **kwargs):
        nonlocal dropped
        if not dropped:
            dropped = True
            await conn.close()
            return False
        return await deliver(question, text, event_id, raw, conn, **kwargs)

    monkeypatch.setattr(gate, "click", observe_click)
    if legacy:
        enqueue = Connection.enqueue

        def legacy_welcome(conn, frame):
            if frame["type"] == "welcome":
                frame = {key: value for key, value in frame.items() if key != "question_opinion"}
            return enqueue(conn, frame)

        monkeypatch.setattr(Connection, "enqueue", legacy_welcome)
    elif delivery_failed:
        monkeypatch.setattr(gate, "_reply_event", interrupt_delivery)
    else:
        monkeypatch.setattr(gate, "_ack_click", lose_first_ack)

    async def control(request):
        action = request.match_info["action"]
        if action == "arrive":
            return web.json_response({"id": await post()})
        if action == "count":
            answer = gate.journal.history.resolve(first)["answer"]
            return web.json_response({"clicks": len(clicks), "keys": len({entry[1] for entry in clicks if entry[1] is not None}),
                                      "turns": len(runner.events), "answer": answer["answer_id"] if answer else None})
        raise web.HTTPNotFound()

    app = web.Application()
    app.router.add_post("/{action}", control)
    service = web.AppRunner(app)
    await service.setup()
    site = web.TCPSite(service, "127.0.0.1", 0)
    await site.start()
    config = tmp_path / "fixture.json"
    config.write_text(json.dumps(dict(first=first, second=second, evidence=str(evidence), legacy=legacy, deliveryFailed=delivery_failed,
                                      port=site._server.sockets[0].getsockname()[1])))
    binary = Path("app/.build/history-transport-tests").resolve()
    try:
        process = await asyncio.create_subprocess_exec(str(binary), f"127.0.0.1:{gate.server.port}",
                                                       gate.auth.pair_code(), str(tmp_path / "app-home"), thread,
                                                       "question-opinion", str(config), stdout=asyncio.subprocess.PIPE,
                                                       stderr=asyncio.subprocess.PIPE)
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=60)
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()
        (evidence / "app.stdout.log").write_bytes(stdout)
        (evidence / "app.stderr.log").write_bytes(stderr)
        assert process.returncode == 0, stderr.decode()[-4000:]
        print(stdout.decode(), end="")
    finally:
        await service.cleanup()

    if legacy:
        assert not dropped and clicks == [(first, None, "첫째 의견")]
        await wait_for_turns(runner, 1)
        assert [event.text for event in runner.events] == ["첫째 의견"]
        return

    assert dropped and len(clicks) == 2
    assert clicks[0] == clicks[1]
    assert clicks[0][0] == first and clicks[0][1] and clicks[0][2] == "첫째의 의견"
    await wait_for_turns(runner, 1)
    (event,) = runner.events
    assert event.raw_message["_hermes_button"]["message_id"] == first
    saved = [row for row in gate.journal.records if row.get("role") == "owner"]
    assert [(row["answer_to"], row["text"]) for row in saved] == [(first, "첫째의 의견")]
    captures = ["opinion-composer.png", "opinion-history.png"]
    if delivery_failed:
        captures.append("opinion-unconfirmed.png")
    for capture in captures:
        assert (evidence / capture).stat().st_size > 0
