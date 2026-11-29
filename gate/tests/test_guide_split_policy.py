import uuid

from aiohttp import ClientSession, UnixConnector
import pytest

from gate.tests.support import airport, registered, gate, client


@pytest.mark.asyncio
async def test_version_inherited_by_supported_split_and_local_patch(gate, client):
    ws, _ = await client.pair(since=0, features=["rooms", "history-v1"])
    first = await gate.send("alpha", "초기 보고", metadata={"hejo_button_policy_version": 1})
    assert (await client.read(ws))["buttons"] == []
    connector = UnixConnector(path=str(gate.server.local.path))
    url = f"http://localhost/local/v1/messages/{first.message_id}"
    oversized = "첫 조각\n" + "a" * 65536 + "\n승인 부탁이라는 표현을 인용한 보고입니다."
    async with ClientSession(connector=connector, trust_env=False) as http:
        async with http.patch(url, json={"employee": "alpha", "text": oversized}) as response:
            assert response.status == 400
        adjusted = await gate.edit_message("alpha", first.message_id, oversized, finalize=False)
        assert adjusted.success
        new_message = [row for row in gate.journal.records if row["type"] == "message"][-1]
        assert new_message["msg_id"] != first.message_id
        async with http.patch(url, json={"employee": "alpha", "text": "승인 부탁이라는 표현을 인용한 완료 보고"}) as response:
            assert response.status == 200
    assert all(row.get("_meta", {}).get("button_policy_version") == 1
               for row in gate.journal.records if row["type"] == "message")
    frames = [await client.read(ws) for _ in gate.journal.records[1:]]
    assert all(frame.get("buttons", []) == [] for frame in frames)
    await ws.close()
