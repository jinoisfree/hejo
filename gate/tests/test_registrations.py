"""AT-HHF-36: live registrations survive plugin rediscovery."""

import importlib.util
import sys
from pathlib import Path
from weakref import ref

import pytest

from gate import registrations


class Adapter:
    is_connected = True


@pytest.fixture
def imports(monkeypatch):
    # Isolate the process registry so tests can use the standard profile keys.
    monkeypatch.delitem(sys.modules, registrations._NAME)
    source = Path(registrations.__file__)

    def load(name):
        spec = importlib.util.spec_from_file_location(name, source)
        module = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, name, module)
        spec.loader.exec_module(module)
        return module

    return load


def test_rediscovery_preserves_live_adapters(imports, monkeypatch):
    first = imports("fixture_a.registrations")
    second = imports("fixture_b.registrations")
    primary, forwarder = Adapter(), Adapter()
    assert first.bind("default", primary)
    assert second.bind("beta", forwarder)

    monkeypatch.delitem(sys.modules, second.__name__)
    reloaded = imports(second.__name__)
    assert reloaded is not second
    for module in (first, second, reloaded):
        assert module.available()
        assert module.connected() is primary
        assert module.connected("beta") is forwarder
        assert module.delivery_scope is first.delivery_scope
        assert module.project_delivery is first.project_delivery


def test_registration_follows_connection_and_object_lifetime(imports):
    first = imports("fixture_a.registrations")
    second = imports("fixture_b.registrations")
    original, replacement = Adapter(), Adapter()
    assert first.bind("beta", original)
    assert second.bind("beta", replacement)
    original.is_connected = False
    first.unbind("beta", original)
    assert first.connected("beta") is replacement

    replacement.is_connected = False
    assert first.connected("beta") is None
    second.unbind("beta", replacement)
    replacement.is_connected = True
    assert first.connected("beta") is None

    discarded = Adapter()
    discarded_ref = ref(discarded)
    assert second.bind("beta", discarded)
    del discarded
    assert discarded_ref() is None
    assert first.connected("beta") is None


def test_version_mismatch_refuses_registration_and_lookup(imports, monkeypatch, caplog):
    first = imports("fixture_a.registrations")
    primary, forwarder = Adapter(), Adapter()
    assert first.bind("default", primary)
    slot = sys.modules[registrations._NAME]
    with monkeypatch.context() as version:
        version.setattr(slot, "version", 1)
        second = imports("fixture_b.registrations")
        assert not first.available()
        assert not second.bind("beta", forwarder)
        assert second.connected() is None
        assert second.connected("beta") is None
    assert first.connected() is primary
    assert first.connected("beta") is None
    assert {row.getMessage() for row in caplog.records} == {"hejo_registry_version_mismatch"}
