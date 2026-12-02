"""The room HTTP schema is the contract of the room settings routes: it names the routes the gate really serves,
and what the gate really answers fits it."""
import json
from pathlib import Path
from uuid import uuid4

from aiohttp import ClientSession
from jsonschema import Draft202012Validator
import pytest

from gate.tests.test_rooms import create

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "hejo-room-http-v1.json").read_text())


def validator(name):
    return Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/" + name})


def test_the_schema_is_valid_and_its_limits_match_the_code():
    from gate.room_permission_preview import MAX_PROMPT_BYTES
    Draft202012Validator.check_schema(SCHEMA)
    assert SCHEMA["x-limits"]["prompt_bytes"] == MAX_PROMPT_BYTES


def test_the_schema_rejects_what_the_gate_rejects():
    request, save = validator("previewRequest"), validator("policySaveRequest")
    assert request.is_valid({"prompt": "x"}) and request.is_valid({"prompt": "x", "prepare": True})
    assert not request.is_valid({"prompt": "x", "prepare": False}) and not request.is_valid({"prompt": "x", "extra": 1})
    approval = "0" * 64
    assert save.is_valid({"prompt": "x", "approval": approval, "reauth": True})
    assert not save.is_valid({"prompt": "x", "approval": approval, "reauth": False})
    assert not save.is_valid({"prompt": "x", "approval": "ABC", "reauth": True})
    assert not validator("shelfItem").is_valid({"kind": "tool", "id": "a", "title": "b", "pinned": False, "internal": "c"})
    pin = validator("shelfPinRequest")
    assert pin.is_valid({"kind": "tool", "id": "a"}) and pin.is_valid({"kind": "guidebook", "id": "a" * 200})
    assert not pin.is_valid({"kind": "tool"}) and not pin.is_valid({"kind": "x", "id": "a"})
    assert not pin.is_valid({"kind": "tool", "id": ""}) and not pin.is_valid({"kind": "tool", "id": "a", "extra": 1})


@pytest.mark.asyncio
async def test_the_routes_are_the_ones_the_gate_serves_and_its_answers_fit(gate, client):
    ws, welcome = await client.pair(features=["rooms"])
    room_id = await create(client, ws)
    thread = str(uuid4())
    await gate.send("room:" + room_id, "합성 질문", metadata={"hermes_profile": "alpha", "thread_id": thread})
    await client.read(ws)
    served = {(route.method, route.resource.canonical)
              for route in gate.server.runner.app.router.routes() if route.resource.canonical.startswith("/v1/rooms/") and route.method != "HEAD"}
    declared = {(route["method"], route["path"]) for route in SCHEMA["x-routes"].values()}
    assert served == declared

    async def provider(room, employee, selected_thread):
        return [{"kind": "tool", "id": "sample-tool", "title": "합성 도구", "internal": "left out"},
                {"kind": "guidebook", "id": "sample-guide", "title": "합성 가이드북"}]

    gate.room_catalog = provider
    base = f"http://127.0.0.1:{gate.server.port}/v1/rooms/{room_id}"
    async with ClientSession(trust_env=False, headers={"Authorization": "Bearer " + welcome["token"]}) as http:
        async with http.get(base + "/permission-policy") as response:
            assert response.status == 200 and response.headers["Cache-Control"] == "no-store"
            validator("policyState").validate(await response.json())
        for body in ({"prompt": "업무 지침: 합성 지침\n가이드북 전체 수정 허용"},
                     {"prompt": "업무 지침: 합성 지침\n가이드북 전체 수정 허용", "prepare": True},
                     {"prompt": "알아볼 수 없는 문장 ㅁㄴㅇㄹ"}):
            async with http.post(base + "/permission-preview", json=body) as response:
                assert response.status == 200
                result = await response.json()
                validator("preview").validate(result)
                assert ("approval" in result) == (result["status"] == "preview" and body.get("prepare") is True)
        async with http.get(f"{base}/threads/{thread}/shelf/alpha") as response:
            assert response.status == 200 and response.headers["Cache-Control"] == "no-store"
            shelf = await response.json()
            validator("shelf").validate(shelf)
            assert [item["id"] for item in shelf["items"]] == ["sample-tool", "sample-guide"]
        async with http.get(f"{base}/threads/{thread}/shelf/nobody") as response:
            assert response.status == 403
            assert "403" in SCHEMA["x-routes"]["roomShelf"]["statuses"]
        # the pin routes: the same checks as the schema declares, and an answer that fits it
        pins = f"{base}/threads/{thread}/shelf/alpha/pins"
        for method, route in (("PUT", "roomShelfPin"), ("DELETE", "roomShelfUnpin")):
            body = {"kind": "tool", "id": "sample-tool"}
            validator("shelfPinRequest").validate(body)
            async with http.request(method, pins, json=body) as response:
                assert response.status == 204 and response.headers["Cache-Control"] == "no-store"
                assert "204" in SCHEMA["x-routes"][route]["statuses"]
            async with http.request(method, pins, json={"kind": "tool"}) as response:
                assert response.status == 400 and "400" in SCHEMA["x-routes"][route]["statuses"]
        async with http.get(f"{base}/threads/{thread}/shelf/alpha") as response:
            validator("shelf").validate(await response.json())
