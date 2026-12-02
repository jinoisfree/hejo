"""AT-HHF-05, 06 and 18: moved modules on both real Hermes editions."""
import asyncio
import importlib
import importlib.abc
import importlib.util
import sys
import uuid

import pytest

from gate.hermes_modules import import_preferred


@pytest.fixture(autouse=True)
def canonical_modules(monkeypatch):
    if importlib.util.find_spec("approval") is None:
        return
    old = {"tools.approval", "tools.clarify_gateway", "tools.slash_confirm", "tools.url_safety"}

    class RejectOldAddresses(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname in old:
                raise ModuleNotFoundError(fullname, name=fullname)
            return None

    for name in old:
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.setattr(sys, "meta_path", [RejectOldAddresses(), *sys.meta_path])


def hermes_module(current, previous):
    package = importlib.util.find_spec(current.split(".")[0])
    if package is not None and package.submodule_search_locations is not None:
        return importlib.import_module(current)
    return importlib.import_module(previous)


async def choose(ws, client, index=0):
    card = await client.read(ws)
    assert card["type"] == "message" and card["buttons"]
    await ws.send_json({
        "v": 1, "type": "click", "msg_id": card["msg_id"],
        "button_id": card["buttons"][index]["id"],
    })
    await client.until(ws, "click_ack")


@pytest.mark.asyncio
async def test_native_buttons_resolve_real_hermes_waiters(gate, client, monkeypatch):
    approval = hermes_module("approval.gate", "tools.approval")
    clarify = hermes_module("approval.clarify_gateway", "tools.clarify_gateway")
    slash = hermes_module("approval.slash_confirm", "tools.slash_confirm")
    session = str(uuid.uuid4())
    monkeypatch.setenv("HERMES_GATEWAY_SESSION", "1")
    monkeypatch.setenv("HERMES_SESSION_KEY", session)
    ws, _ = await client.pair()
    loop = asyncio.get_running_loop()
    waiting = loop.create_future()
    approval.register_gateway_notify(session, lambda data: loop.call_soon_threadsafe(waiting.set_result, data))
    request = asyncio.create_task(asyncio.to_thread(
        approval.request_tool_approval, "fixture", "Fixture decision"))
    try:
        await asyncio.wait_for(asyncio.shield(waiting), 5)
        assert (await gate.send_exec_approval("alpha", "fixture", session)).success
        await choose(ws, client)
        assert (await asyncio.wait_for(asyncio.shield(request), 5))["approved"] is True
    finally:
        approval.unregister_gateway_notify(session)
        await request

    for direct in (False, True):
        identifier = str(uuid.uuid4())
        clarify.register(identifier, session, "Fixture question", ["First", "Second"])
        assert (await gate.send_clarify("alpha", "Fixture question", ["First", "Second"],
                                        identifier, session)).success
        await choose(ws, client, -1 if direct else 0)
        if direct:
            assert clarify.get_pending_for_session(session).awaiting_text is True
            assert clarify.resolve_gateway_clarify(identifier, "Fixture text")
        assert clarify.wait_for_response(identifier, 1) == ("Fixture text" if direct else "First")

    handled = []

    async def confirm(choice):
        handled.append(choice)
        return "Fixture completed"

    identifier = str(uuid.uuid4())
    slash.register(session, identifier, "fixture", confirm)
    assert (await gate.send_slash_confirm("alpha", "Confirm", "Fixture command", session, identifier)).success
    await choose(ws, client)
    assert handled == ["once"]
    assert slash.get_pending(session) is None
    await ws.close()


@pytest.mark.asyncio
async def test_image_import_and_redirect_guard(gate, client, monkeypatch):
    import httpx

    safety = hermes_module("utils.url_safety", "tools.url_safety")
    original_check = safety.is_safe_url
    image = "https://media.invalid/image"
    redirect = "https://media.invalid/redirect"
    private = "http://127.0.0.1/private"
    body = b"\x89PNG\r\n\x1a\nfixture"
    requested = []

    async def respond(request):
        requested.append(str(request.url))
        if str(request.url) == redirect:
            return httpx.Response(302, headers={"location": private})
        assert str(request.url) == image
        return httpx.Response(200, headers={"content-type": "image/png"}, content=body)

    monkeypatch.setattr(safety, "is_safe_url", lambda url: url in (image, redirect) or original_check(url))
    monkeypatch.setattr(safety, "create_ssrf_safe_async_client",
                        lambda **options: httpx.AsyncClient(transport=httpx.MockTransport(respond), **options))
    assert (await gate.send_image("alpha", image)).success
    assert (await gate.send_image("alpha", redirect)).success
    assert requested == [image, redirect]
    attached, rejected = gate.journal.records
    file, = attached["files"]
    path, _ = gate.files.registered("alpha", file["file_id"])
    assert path.read_bytes() == body
    assert not rejected["files"] and "media.invalid" not in rejected["text"]


@pytest.mark.parametrize("package_kind", ("absent", "plain-module", "broken-package"))
def test_preferred_address_only_falls_back_when_address_is_missing(tmp_path, monkeypatch, package_kind):
    package = "fixture_preferred"
    previous = "fixture_previous"
    (tmp_path / f"{previous}.py").write_text("MARKER = 'previous'\n")
    if package_kind == "plain-module":
        (tmp_path / f"{package}.py").write_text("")
    elif package_kind == "broken-package":
        (tmp_path / package).mkdir()
        (tmp_path / package / "__init__.py").write_text("")
        (tmp_path / package / "moved.py").write_text("import fixture_missing_dependency\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        if package_kind == "broken-package":
            with pytest.raises(ModuleNotFoundError) as error:
                import_preferred(package + ".moved", previous)
            assert error.value.name == "fixture_missing_dependency"
            assert previous not in sys.modules
        else:
            assert import_preferred(package + ".moved", previous).MARKER == "previous"
    finally:
        for name in (package, previous):
            sys.modules.pop(name, None)
