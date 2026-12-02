"""Isolated integration fixtures. The runner substitutes agent turns, never transport/auth."""
import asyncio
from contextlib import asynccontextmanager
import os
import shutil
import tempfile
import uuid
from pathlib import Path
import pytest
import pytest_asyncio


def pytest_sessionfinish(session, exitstatus):
    """Remove an explicit --basetemp under the system temp dir when the run ends.

    pytest never prunes a given --basetemp, and every airport fixture builds a full
    HERMES_HOME, so `--basetemp=$(mktemp -d /tmp/xyz.XXXX)/t` runs pile up gigabytes.
    The now-empty mktemp parent goes too. Set HEJO_KEEP_BASETEMP=1 to keep it.
    """
    given = session.config.option.basetemp
    if not given or os.environ.get("HEJO_KEEP_BASETEMP") or hasattr(session.config, "workerinput"):
        return
    base = Path(given).resolve()
    roots = {Path(root).resolve() for root in ("/tmp", tempfile.gettempdir())}
    if not any(base != root and base.is_relative_to(root) for root in roots):
        return
    shutil.rmtree(base, ignore_errors=True)
    parent = base.parent
    if parent not in roots and any(parent.is_relative_to(root) for root in roots):
        try:
            parent.rmdir()
        except OSError:
            pass  # not empty: someone else's files live there


@pytest.fixture
def airport(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    for key in tuple(os.environ):
        if key.startswith(("GATEWAY_", "HEJO_", "HERMES_PROFILE", "HERMES_TEAM_")):
            if key != "HEJO_TEAM_KIT_LIB":
                monkeypatch.delenv(key, raising=False)
    library = os.environ.get("HEJO_TEAM_KIT_LIB")
    if library:
        monkeypatch.syspath_prepend(library)
    from hermes_cli.profiles import create_profile
    for name in ("alpha", "beta"):
        create_profile(name, no_alias=True, no_skills=True)
    return tmp_path


@pytest.fixture
def registered(airport):
    from hermes_cli.plugins import PluginContext, PluginManager
    from hermes_cli.plugins_manifest import PluginManifest
    from gate import register
    manager = PluginManager()
    manifest = PluginManifest(name="hejo", kind="platform", source="user")
    register(PluginContext(manifest, manager))
    return manager


@asynccontextmanager
async def connected_forwarders(primary):
    """Use real per-profile adapter entry points with the test's local turn handler."""
    from gate.adapter import HejoAdapter
    from gateway.config import PlatformConfig

    adapters = []
    original_set_store = primary.set_session_store

    async def handle(event):
        if primary._message_handler:
            return await primary._message_handler(event)

    def set_session_store(store):
        original_set_store(store)
        for adapter in adapters:
            adapter.set_session_store(store)

    primary.set_session_store = set_session_store
    try:
        for employee in primary.employees():
            identifier = employee["id"]
            if identifier == "default":
                continue
            adapter = HejoAdapter(PlatformConfig(enabled=True, extra={"role": "forwarder"}))
            adapter.set_owner_profile(identifier)
            adapter.set_message_handler(handle)
            assert await adapter.connect()
            adapters.append(adapter)
        yield primary
    finally:
        for adapter in reversed(adapters):
            await adapter.disconnect()
        primary.set_session_store = original_set_store


def use_fixture_ingress(primary):
    """Keep the fake profile adapters attached across a fixture's reconnects."""
    original_connect, original_disconnect = primary.connect, primary.disconnect
    context = None

    async def connect(**kwargs):
        nonlocal context
        connected = await original_connect(**kwargs)
        if connected and context is None:
            context = connected_forwarders(primary)
            await context.__aenter__()
        return connected

    async def disconnect():
        nonlocal context
        try:
            if context is not None:
                await context.__aexit__(None, None, None)
                context = None
        finally:
            await original_disconnect()

    primary.connect = connect
    primary.disconnect = disconnect
    return primary


@pytest_asyncio.fixture
async def gate(registered):
    from gateway.config import PlatformConfig
    from gate.adapter import HejoAdapter
    adapter = use_fixture_ingress(HejoAdapter(
        PlatformConfig(enabled=True, extra={"listen": ["127.0.0.1"], "port": 0})))
    assert await adapter.connect()
    try:
        yield adapter
    finally:
        await adapter.disconnect()


@pytest.fixture
def runner(gate):
    from gateway.authz_mixin import GatewayAuthorizationMixin
    from gateway.config import GatewayConfig

    class TurnRunner(GatewayAuthorizationMixin):
        def __init__(self):
            self.events = []
            self.keys = []
            self.denied = []
            self.config = GatewayConfig()
            self.adapters = {gate.platform: gate}

        async def handle(self, event):
            if self._is_user_authorized(event.source):
                self.events.append(event)
                self.keys.append(gate._event_session_key(event))
            else:
                self.denied.append(event)

    value = TurnRunner()
    gate.set_message_handler(value.handle)
    return value


@pytest_asyncio.fixture
async def client(gate):
    from aiohttp import ClientSession
    from jsonschema import Draft202012Validator
    from gate.server import SCHEMA
    validator = Draft202012Validator({**SCHEMA, "oneOf": [{"$ref": "#/$defs/serverFrame"}]})

    class Client:
        async def open(self, **hello):
            ws = await session.ws_connect(f"http://127.0.0.1:{gate.server.port}/v1/ws")
            await ws.send_json({"v": 1, "type": "hello", "device_name": "Test device", "app_version": "test", **hello})
            first = await self.read(ws)
            if first["type"] == "welcome" and "since" not in hello:
                # Initial replay is now mandatory even for an empty page. Tests that
                # inspect handshake ordering use a raw socket instead of this helper.
                initial = await self.read(ws)
                assert initial["type"] == "sync_done"
                assert initial["through"] == first["head_seq"] and not initial["more"]
            return ws, first

        async def pair(self, **hello):
            return await self.open(pair_code=gate.auth.pair_code(), **hello)

        async def read(self, ws):
            frame = await ws.receive_json(timeout=5)
            validator.validate(frame)
            return frame

        async def until(self, ws, typ):
            frames = []
            while True:
                frame = await self.read(ws)
                frames.append(frame)
                if frame["type"] == typ:
                    return frames

        async def send(self, ws, thread=None, **fields):
            await ws.send_json({"v": 1, "type": "send", "id": str(uuid.uuid4()),
                                "employee": "alpha", "thread": thread or str(uuid.uuid4()),
                                "text": "test request", "client_msg_id": str(uuid.uuid4()), **fields})

    async with ClientSession(trust_env=False) as session:
        yield Client()


async def wait_for_turns(runner, count):
    async with asyncio.timeout(3):
        while len(runner.events) + len(runner.denied) < count:
            await asyncio.sleep(0.01)
