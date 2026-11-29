"""Scoped AT-GB-03/04/12 checks through the public member state and history endpoints."""
import asyncio
import time
import uuid

from aiohttp import ClientSession
import pytest

from gate.tests.support import airport, registered, gate, client, runner, wait_for_turns
from gate.tests.test_history_transport import context
from hub.server import Hub
from hub.state import MAX_BYTES, MAX_DEFER_BYTES, MAX_DEFER_ITEMS, encoded


class StateAPI:
    def __init__(self, http, hub, token):
        self.http, self.base, self.token = http, f"http://127.0.0.1:{hub.port}", token

    @classmethod
    async def signup(cls, http, hub):
        async with http.post(f"http://127.0.0.1:{hub.port}/v1/signup",
                             json={"account": "fixture", "password": "fixture password", "device_name": "fixture"}) as r:
            assert r.status == 200
            return cls(http, hub, (await r.json())["token"])

    async def state(self, method="GET", *, items=None, query="", defer=False):
        headers = {"Authorization": "Bearer " + self.token}
        if defer:
            headers["X-Hejo-State-Defer"] = "1"
        async with self.http.request(method, self.base+"/v1/me/state"+query, headers=headers,
                                     json={"items": items} if items is not None else None) as r:
            assert r.headers.get("X-Hejo-State-Defer") == "1" if r.status == 200 else True
            return r.status, await r.json()


def entry(value="1", *, at=None, device="fixture"):
    return {"v": value, "at": time.time() if at is None else at, "dev": device}


@pytest.mark.asyncio
async def test_hub_defer_get_wait_legacy_write_and_physical_delete(tmp_path):
    hub = Hub(tmp_path/"hub")
    hub.state_wait_seconds = 1
    await hub.start(["127.0.0.1"], 0)
    try:
        async with ClientSession(trust_env=False) as http:
            api = await StateAPI.signup(http, hub)
            key = "defer:" + str(uuid.uuid4())
            waiting = [asyncio.create_task(api.state(query="?wait=0", defer=flag)) for flag in (True, False)]
            await asyncio.sleep(.02)
            assert (await api.state("PATCH", items={key: entry()}, defer=True))[0] == 200
            new, old = await asyncio.gather(*waiting)
            assert key in new[1]["items"] and key not in old[1]["items"]
            for value in ("1", None):
                assert (await api.state("PATCH", items={key: entry(value)}))[1] == {"error": "defer_unsupported"}
            confirm = key.replace("defer:", "confirm:")
            for value in ("1", None):
                _, snapshot = await api.state("PATCH", items={confirm: entry(value)})
                assert key not in snapshot["items"]
                assert (await api.state(defer=True))[1]["items"][key]["v"] == "1"
            assert (await api.state("PATCH", items={key: entry(None)}, defer=True))[0] == 200
            assert key not in (await api.state(defer=True))[1]["items"]
    finally:
        await hub.stop()


@pytest.mark.asyncio
@pytest.mark.parametrize("boundary", ["count", "bytes", "document"])
async def test_hub_rejects_only_overflow_and_preserves_all_existing_defers(tmp_path, boundary):
    hub = Hub(tmp_path/"hub")
    await hub.start(["127.0.0.1"], 0)
    try:
        async with ClientSession(trust_env=False) as http:
            api = await StateAPI.signup(http, hub)
            if boundary == "count":
                items = {f"defer:{i}": entry(at=1) for i in range(MAX_DEFER_ITEMS)}
            else:
                items = {"defer:first": entry(at=1)}
                if boundary == "bytes":
                    while True:
                        next_item = {f"defer:{str(len(items)).zfill(192)}": entry(at=1, device="d"*200)}
                        if len(encoded({**items, **next_item})) > MAX_DEFER_BYTES:
                            extra = next_item
                            break
                        items.update(next_item)
                else:
                    record = entry("x"*4096, at=1)
                    while len(encoded({"rev": 1, "items": items})) < MAX_BYTES-5000:
                        items["layout:"+str(len(items))] = record
                    current = len(encoded({"rev":1,"items":items}))
                    if current < MAX_BYTES-4096:
                        items["layout:last"] = record
                        current = len(encoded({"rev":1,"items":items}))
                    overhead = len(encoded({"rev":1,"items":{**items,"layout:fill":entry("",at=1)}}))-current
                    items["layout:fill"] = entry("x"*(MAX_BYTES-current-overhead-8),at=1)
            if boundary != "bytes":
                extra = {"defer:excess": entry(at=2)}
            code, saved = await api.state("PATCH", items=items, defer=True)
            assert code == 200
            assert await api.state("PATCH", items=extra, defer=True) == (400, {"error": "defer_full"})
            assert (await api.state(defer=True))[1] == saved
            first = max(items, key=len) if boundary == "bytes" else next(iter(items))
            assert (await api.state("PATCH", items={first: entry(None)}, defer=True))[0] == 200
            assert (await api.state("PATCH", items=extra, defer=True))[0] == 200
    finally:
        await hub.stop()


@pytest.mark.asyncio
@pytest.mark.parametrize("decision", ["승인", "거절"])
async def test_gate_negotiation_legacy_confirm_and_final_receipts(gate, client, runner, decision):
    gate.config.extra["allowed_users"] = ["owner"]
    thread = str(uuid.uuid4())
    ws, welcome = await client.pair(since=0, features=["rooms", "history-v1", "history-defer-v1"])
    old, unsupported = await client.pair(since=0, features=["rooms", "history-v1"])
    async with ClientSession(trust_env=False) as http:
        async def post(kind, app, body):
            async with http.post(f"http://127.0.0.1:{gate.server.port}/v1/history/{kind}", json=body,
                                 headers={"Authorization":"Bearer "+app["token"]}) as r:
                return r.status, await r.json()

        session = welcome["history"]["session"]
        old_session = unsupported["history"]["session"]
        assert (await post("context", unsupported, context(old_session, deferReady=True)))[0] == 400
        code, current = await post("context", welcome, context(session, deferReady=True))
        assert code == 200
        code, before = await post("context", unsupported, context(old_session))
        assert code == 200

        async def messages(w, ctx):
            code, value = await post("query", w, {"session":w["history"]["session"],
                "context":ctx["context"], "request":"fixture-messages", "kind":"messages", "scope":"alpha",
                "target":{"room":"alpha","thread":thread}})
            assert code == 200
            return value

        def buttons(labels):
            return [{"label":label,"style":"default"} for label in labels]

        sent = await gate.send("alpha", "확정할까요?", metadata={"thread_id":thread, "hejo_reply_state":"asked",
                "hejo_button_policy_version":1, "hejo_buttons":buttons(("승인","거절","의견","확인"))})
        assert sent.success
        identifier=sent.message_id
        row, hidden = await client.read(ws), await client.read(old)
        assert row["buttons"][-1]["id"].startswith("defer:") and hidden["buttons"] == []
        assert (await messages(unsupported, before))["items"][0]["buttons"] == []
        assert not (await messages(unsupported, before))["root"]["waitingButtonIDs"]

        async def click(conn, button, **fields):
            await conn.send_json({"v":1,"type":"click","id":str(uuid.uuid4()), "msg_id":identifier,
                                  "button_id":button["id"], **fields})

        await click(old, row["buttons"][0])
        assert (await client.read(old))["code"] == "button_expired"
        await click(ws, row["buttons"][-1])
        assert (await client.read(ws))["code"] == "button_expired"
        await client.send(old,thread=thread,text="확인")
        await wait_for_turns(runner,1)
        legacy_patch = {"confirm:"+identifier:entry()}
        code, changed = await post("context",welcome,context(session,2,deferReady=True,items=legacy_patch))
        assert code == 200
        assert (await messages(welcome, changed))["root"]["waitingButtonIDs"] == [identifier]
        held = {**legacy_patch,"defer:"+identifier:entry()}
        code, deferred = await post("context",welcome,context(session,3,deferReady=True,items=held))
        assert code == 200
        page = await messages(welcome,deferred)
        assert not page["root"]["waitingButtonIDs"] and page["items"][0]["answer"] is None
        assert len(page["items"][0]["buttons"]) == 4
        await click(ws,next(b for b in row["buttons"] if b["label"] == decision))
        await wait_for_turns(runner,2)
        assert [event.text for event in runner.events] == ["확인",decision]
        # A completion repaint is allowed to remove all published buttons.
        await gate.edit_message("alpha",identifier,"처리 완료",finalize=True,metadata={"hejo_buttons":[]})
        code, states = await post("query",welcome,{"session":session,"context":deferred["context"],
                    "request":"fixture-receipt","kind":"message_state","scope":"home","target":[identifier]})
        assert code == 200 and states["items"][0]["finalDecision"] is True

        mail = await gate.send("alpha","등록 위치를 골라 주세요.",metadata={"thread_id":thread,
               "hejo_button_policy_version":1,"hejo_reply_state":"asked","hejo_buttons":buttons(("메모","메모+노션","확인"))})
        page = await messages(welcome,deferred)
        mail_row = next(r for r in page["items"] if r["msg_id"] == mail.message_id)
        assert len(mail_row["buttons"]) == 3 and not mail_row["buttons"][-1]["id"].startswith("defer:")
        await ws.send_json({"v":1,"type":"click","id":str(uuid.uuid4()),"msg_id":mail.message_id,
                            "button_id":mail_row["buttons"][-1]["id"]})
        await wait_for_turns(runner,3)
        assert runner.events[-1].text == "확인"
    await ws.close()
    await old.close()
