"""AT-HHF-36: isolated imports share only live adapter registrations."""

import importlib.util
import sys
from pathlib import Path

from gate import registrations


def test_reloaded_import_and_identity_safe_disconnect(monkeypatch, caplog):
    source = Path(registrations.__file__)

    def load(name):
        spec = importlib.util.spec_from_file_location(name, source)
        module = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, name, module)
        spec.loader.exec_module(module)
        return module

    class Adapter:
        is_connected = True

    first = load("fixture_a.registrations")
    second = load("fixture_b.registrations")
    primary, old, replacement = Adapter(), Adapter(), Adapter()
    try:
        assert first.bind("default", primary)
        assert second.bind("beta", old)
        assert first.connected("beta") is old
        assert second.connected() is primary
        assert first.delivery_scope is second.delivery_scope
        assert first.project_delivery is second.project_delivery

        monkeypatch.delitem(sys.modules, second.__name__)
        reloaded = load(second.__name__)
        assert first.connected("beta") is None
        assert not second.bind("beta", old)
        assert reloaded.bind("beta", replacement)
        second.unbind("beta", old)
        assert first.connected("beta") is replacement
        reloaded.unbind("beta", replacement)
        assert first.connected("beta") is None

        with monkeypatch.context() as version:
            version.setattr(first._state, "version", -1)
            assert not reloaded.bind("beta", replacement)
            assert reloaded.connected() is None
            assert reloaded.connected("beta") is None
        assert first.connected() is primary
        assert {row.getMessage() for row in caplog.records} == {"hejo_registry_version_mismatch"}
    finally:
        first.unbind("default", primary)
        first.unbind("beta", old)
        first.unbind("beta", replacement)
