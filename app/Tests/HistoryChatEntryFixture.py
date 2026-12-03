"""Isolated gate and AppKit frame evidence for chat room entry."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import time

from aiohttp import web
import pytest

from gate.history import HistoryError, HistorySession
from gate.tests.support import airport, client, gate, pytest_sessionfinish, registered
from app.Tests.HistoryAutoloadFixture import fixture_id


BRANCH_CASES = ("late", "switch", "navigate", "concurrent", "failure-retry", "reconnect")
branch_matrix = os.environ.get("THREAD_VIEW_CASE") == "branch" and not os.environ.get("THREAD_VIEW_BRANCH_CASE")


@pytest.mark.asyncio
@pytest.mark.parametrize("branch_case", BRANCH_CASES if branch_matrix else [os.environ.get("THREAD_VIEW_BRANCH_CASE")])
async def test_chat_entry(gate, tmp_path, client, branch_case):
    evidence = Path(os.environ.get("CHAT_ENTRY_EVIDENCE", ".build/chat-entry/acceptance")).resolve()
    if branch_matrix:
        evidence /= branch_case
    evidence.mkdir(parents=True, exist_ok=True)
    threads = [fixture_id(5000 + i) for i in range(130)]
    beta = [fixture_id(6000 + i) for i in range(3)] + [threads[9]]
    thread_view = os.environ.get("THREAD_VIEW_CASE")
    near_reply = None
    roots = []
    end_replies = []
    end_thread = threads[125]
    for room, keys in (("alpha", threads), ("beta", beta)):
        for index, key in enumerate(keys):
            result = await gate.send(room, (f"Fixture {index + 1}\n" + "One more line\n" * 4).strip(),
                                     metadata={"thread_id": key})
            assert result.success
            if room == "alpha":
                roots.append(result.message_id)
            if room == "alpha" and index == 9:
                reply = await gate.send(room, "\n".join(f"Reply fixture line {i}" for i in range(48)),
                                        metadata={"thread_id": key})
                assert reply.success
            if thread_view == "background" and room == "alpha" and key == threads[-1]:
                for text in ("Before", "Fixture reading marker", "After"):
                    sent = await gate.send(room, text, metadata={"thread_id": key})
                    assert sent.success
                    if text == "Fixture reading marker":
                        near_reply = sent.message_id
            if room == "alpha" and key == end_thread:
                for number in range(64):
                    text = (f"End fixture {number}" if number < 63 else
                            "\n".join(f"Last long reply line {line}" for line in range(64)))
                    sent = await gate.send(room, text, metadata={"thread_id": key})
                    assert sent.success
                    end_replies.append(sent.message_id)

    queries = []
    held = asyncio.Event()
    held.set()
    hold = None
    original = gate.server.history_query

    async def query(session, context, document, rooms):
        fields = {key: document.get(key) for key in ("kind", "scope", "anchor")}
        cursor = document.get("cursor")
        target = document.get("target")
        entry = dict(fields, cursor=bool(cursor), began=time.monotonic(),
                     thread=target.get("thread") if isinstance(target, dict) else None)
        if cursor:
            entry["cursorID"] = hashlib.sha256(cursor.encode()).hexdigest()[:16]
        queries.append(entry)
        try:
            if hold == "hold-all":
                await asyncio.wait_for(held.wait(), timeout=12)
            if document["kind"] == "threads" and document["scope"] == "alpha":
                if hold == "hold-alpha" or hold == "hold-anchor" and document.get("anchor"):
                    entry["held"] = True
                    await asyncio.wait_for(held.wait(), timeout=10)
            if hold == "hold-end" and document["kind"] == "resolve" and \
                    entry["thread"] == end_thread and not document.get("anchor"):
                entry["held"] = True
                await asyncio.wait_for(held.wait(), timeout=10)
            response = await original(session, context, document, rooms)
            if document["kind"] == "threads":
                entry["threads"] = [row.get("key", {}).get("thread") for row in response["items"]]
            return response
        except HistoryError as error:
            entry["error"] = error.code
            raise
        finally:
            entry["ended"] = time.monotonic()

    gate.server.history_query = query

    send_barrier = asyncio.Event()
    destination = {}
    attempts = []
    receive = gate.receive

    async def delayed_send(frame, conn, **kwargs):
        if thread_view and frame["type"] == "send":
            attempts.append(frame["client_msg_id"])
            destination.update(room=frame.get("room") or frame["employee"], thread=frame["thread"])
            await asyncio.wait_for(send_barrier.wait(), timeout=20)
            if thread_view == "failure" and not destination.get("rejected"):
                destination["rejected"] = True
                await gate.server.error("too_large", frame["id"], conn)
                return
        return await receive(frame, conn, **kwargs)

    gate.receive = delayed_send
    if thread_view == "branch":
        assert branch_case in BRANCH_CASES
        branch_seen, branch_done = asyncio.Event(), asyncio.Event()
        direct_ids, deliveries = [], []
        peer_id = fixture_id(8001)
        peer, _ = await client.pair() if branch_case == "concurrent" else (None, None)
        original_branch = gate.thread_branch

        def branch_row(identifier):
            return next((r for r in gate.journal.records
                         if r.get("_meta", {}).get("branch_client_msg_id") == identifier), None)

        async def observed_branch(frame, conn):
            identifier = frame["client_msg_id"]
            if identifier == peer_id:
                return await original_branch(frame, conn)
            first = identifier not in direct_ids
            direct_ids.append(identifier)
            began = time.monotonic()
            branch_seen.set()
            if first and branch_case == "failure-retry" and len(direct_ids) == 1:
                return await gate.server.error("thread_not_found", frame["id"], conn)
            if first and branch_case in {"late", "switch", "navigate", "reconnect"}:
                await asyncio.sleep(8 if branch_case == "late" else 1)
            if first and peer is not None:
                await peer.send_json(dict(frame, id=peer_id, client_msg_id=peer_id))
                while not branch_row(peer_id):
                    await client.read(peer)
            await original_branch(frame, conn)
            row = branch_row(identifier)
            assert row is not None
            deliveries.append(dict(child=row["thread"], first=first, elapsed=time.monotonic() - began))
            if peer is not None and len(deliveries) == 2:
                # Interleave a stale foreign row even inside the old gate's private confirmation.
                await conn.send(gate.journal.replay(branch_row(peer_id)))
            branch_done.set()
        gate.thread_branch = observed_branch
    pairing = gate.auth.pair_code()

    async def control(request):
        nonlocal hold
        action = request.match_info["action"]
        if action == "branch-seen":
            await asyncio.wait_for(branch_seen.wait(), 5)
            return web.json_response(True)
        if action == "branch-child":
            await asyncio.wait_for(branch_done.wait(), 15)
            return web.json_response(deliveries[0]["child"])
        if action == "branch-replay":
            for conn in tuple(gate.server.connections):
                for identifier in (peer_id, direct_ids[-1]):
                    row = branch_row(identifier)
                    if row:
                        await conn.send(gate.journal.replay(row))
            return web.json_response(True)
        if action == "answer":
            response = await gate.send(destination["room"], "Fixture answer", metadata={
                "thread_id": destination["thread"], "expect_edits": True})
            destination["answer"] = response.message_id
            return web.json_response(response.message_id)
        if action == "grow":
            response = await gate.edit_message(destination["room"], destination["answer"],
                                               "Fixture answer\n" * 12, finalize=False)
            assert response.success
            return web.json_response({})
        if action == "background":
            room, thread = destination["room"], destination["thread"]
            response = await gate.send(room, "Fixture stream", metadata={"thread_id": thread})
            for index in range(3):
                await gate.edit_message(room, response.message_id, ("Line\n" * (index + 1)) + "Tail", finalize=False)
                await asyncio.sleep(0.05)
            attachment = tmp_path / "fixture-background.txt"
            attachment.write_text("Attachment", encoding="utf-8")
            attached = await gate.send_document(room, str(attachment), metadata={"thread_id": thread})
            assert attached.success
            await gate._record({"type": "message", "role": "owner", "employee": room,
                                "thread": fixture_id(7004), "msg_id": fixture_id(7005),
                                "client_msg_id": fixture_id(7006), "text": "Fixture other device",
                                "files": [], "buttons": [], "reply_state": None, "ts": "2026-01-01T00:00:00Z"})
            created = await gate.send(room, "Fixture background root", metadata={"thread_id": fixture_id(7001)})
            assert created.success
            await gate._record({"v": 1, "type": "message", "role": "employee", "employee": room,
                                "thread": fixture_id(7002), "msg_id": fixture_id(7003),
                                "branch_from": {"thread": thread}, "text": "Fixture remote branch",
                                "files": [], "buttons": [], "reply_state": None,
                                "ts": "2026-01-01T00:00:00Z"})
            return web.json_response([fixture_id(7001), response.message_id, attached.message_id])
        if action == "confirm":
            send_barrier.set()
            return web.json_response({})
        if action == "held":
            return web.json_response(any(row.get("held") and "ended" not in row for row in queries))
        queries.append({"control": action, "at": time.monotonic()})
        if action.startswith("hold-"):
            hold = action
            held.clear()
        elif action == "release":
            hold = None
            held.set()
        elif action == "reconnect":
            # The old waiter stays at the barrier. Only new requests continue.
            hold = None
            await asyncio.gather(*(connection.close() for connection in tuple(gate.server.connections)))
        elif action == "middle":
            # A realistic cached reply page, created outside the app's query budget.
            session = HistorySession(gate.journal.history)
            page = session.messages(context="fixture", request="fixture-cache", key=("alpha", end_thread),
                                    anchor=end_replies[2])
            return web.json_response(page)
        elif action == "delete":
            await gate._record({"type": "delete", "scope": "thread", "room": "alpha", "thread": threads[9]})
        elif action == "allow-pair":
            return web.json_response(gate.auth.pair_code())
        else:
            raise web.HTTPBadRequest()
        return web.json_response({})

    app = web.Application()
    app.router.add_post("/control/{action}", control)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    fixture = tmp_path / "chat-entry.json"
    fixture.write_text(json.dumps(dict(threads=threads, beta=beta, reply=reply.message_id, roots=roots,
                                       endReplies=end_replies, nearReply=near_reply,
                                       port=site._server.sockets[0].getsockname()[1],
                                       evidence=str(evidence))), encoding="utf-8")
    trace = evidence / "layout.jsonl"
    trace.unlink(missing_ok=True)
    process = await asyncio.create_subprocess_exec(
        str(Path("app/.build/history-transport-tests").resolve()),
        f"127.0.0.1:{gate.server.port}", pairing, str(tmp_path / "app-home"), threads[9],
        "chat-entry", str(fixture), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        env={**os.environ, "HEJO_THREE_TAP_TRACE": str(trace), "THREAD_VIEW_BRANCH_CASE": branch_case or ""})
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=60)
        (evidence / "app.stdout.log").write_bytes(stdout)
        (evidence / "app.stderr.log").write_bytes(stderr)
        assert process.returncode == 0, stderr.decode()[-4000:]
        print(stdout.decode(), end="")
        if thread_view:
            assert b"THREAD VIEW PASS" in stdout
            if thread_view == "branch":
                assert branch_done.is_set() and not attempts
                assert len(set(direct_ids)) == (2 if branch_case == "failure-retry" else 1)
                own = [r for r in gate.journal.records if r.get("_meta", {}).get("branch_client_msg_id") in direct_ids]
                assert len(own) == 1
                if peer is not None:
                    assert branch_row(peer_id)["thread"] != own[0]["thread"]
                (evidence / "branch-delivery.json").write_text(json.dumps(dict(
                    deliveries=deliveries, own=own[0]["thread"],
                    other=branch_row(peer_id)["thread"] if peer is not None else None)))
                return
            assert len(attempts) == (2 if thread_view == "failure" else 0 if thread_view == "reject" else 1)
            confirmed = [row for row in gate.journal.records if row.get("client_msg_id") in attempts]
            assert len(confirmed) == (0 if thread_view == "reject" else 1)
            if confirmed:
                assert confirmed[0]["thread"] == destination["thread"]
            return
        assert trace.stat().st_size > 0
        held_for_warm = next(row for row in queries if row.get("held"))
        assert sum(row.get("held", False) and row.get("thread") == end_thread for row in queries) == 4
        for image in ("direct-card-first.png", "direct-pile-first.png", "direct-root-first.png",
                      "account-switch-first.png"):
            assert (evidence / image).stat().st_size > 0
        assert held_for_warm["kind"] == "threads" and not held_for_warm["anchor"]
        anchor = [row for row in queries if row.get("anchor") == threads[9] and row["kind"] == "threads"]
        assert any(row.get("threads") == threads[9:59] and not row["cursor"] for row in anchor)
        assert any(row.get("threads") == threads[:9] and row["cursor"] for row in anchor)
        ambiguous = next(index for index, row in enumerate(queries)
                         if row.get("scope") == "home" and row.get("anchor") == threads[9]
                         and row.get("error") == "target_missing")
        fallback = [row for row in queries[ambiguous + 1:]
                    if row.get("scope") == "home" and row.get("kind") == "threads" and not row["anchor"]]
        assert [len(row["threads"]) for row in fallback[:3]] == [50, 50, 34]
        assert [row["cursor"] for row in fallback[:3]] == [False, True, True]
        cursor_ends = {}
        for row in queries:
            cursor_id = row.get("cursorID")
            if cursor_id is not None:
                assert cursor_ends.get(cursor_id, 0) <= row["began"], "concurrent duplicate cursor"
                cursor_ends[cursor_id] = row["ended"]
        restart_evidence = evidence / "restart"
        restart_evidence.mkdir(exist_ok=True)
        restart_fixture = tmp_path / "restart.json"
        restart_values = json.loads(fixture.read_text(encoding="utf-8"))
        restart_values["evidence"] = str(restart_evidence)
        restart_fixture.write_text(json.dumps(restart_values), encoding="utf-8")
        # Use the first process's application data directory with a fresh process and pairing.
        process = await asyncio.create_subprocess_exec(
            str(Path("app/.build/history-transport-tests").resolve()),
            f"127.0.0.1:{gate.server.port}", gate.auth.pair_code(), str(tmp_path / "app-home"),
            threads[9], "chat-entry", str(restart_fixture), "restart",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=45)
        (restart_evidence / "app.stdout.log").write_bytes(stdout)
        (restart_evidence / "app.stderr.log").write_bytes(stderr)
        assert process.returncode == 0 and b"CHAT ENTRY RESTART PASS" in stdout, stderr.decode()[-4000:]
        print(stdout.decode(), end="")
    finally:
        held.set()
        if process.returncode is None:
            process.kill()
            await process.wait()
        (evidence / "requests.json").write_text(json.dumps(queries, indent=2), encoding="utf-8")
        await runner.cleanup()
