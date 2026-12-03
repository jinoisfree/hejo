"""Process-local transport registration shared by all hejo plugin imports."""

from contextvars import ContextVar
import logging
import sys
from threading import RLock
from types import ModuleType
from weakref import ref

_NAME = "_hermes_hejo_gate_registrations"
_VERSION = 2  # Entries are weak references without import-generation metadata.
log = logging.getLogger(__name__)


def _new_state():
    state = ModuleType(_NAME)
    state.version = _VERSION
    state.lock = RLock()
    state.adapters = {}
    state.delivery_scope = ContextVar("hejo_delivery_scope", default=None)
    state.project_delivery = ContextVar("hejo_project_delivery", default=None)
    return state


_state = sys.modules.get(_NAME)
if _state is None:
    _state = sys.modules.setdefault(_NAME, _new_state())

# A turn admitted by the primary carries this context into the recipient's code.
# An incompatible import cannot join the registry or see another edition's context.
_context = _state if getattr(_state, "version", None) == _VERSION else _new_state()
delivery_scope = _context.delivery_scope
project_delivery = _context.project_delivery


def _shared_state():
    state = sys.modules.get(_NAME)
    if getattr(state, "version", None) != _VERSION:
        log.warning("hejo_registry_version_mismatch")
        return None
    return state


def available():
    return _shared_state() is not None


def bind(profile, adapter):
    state = _shared_state()
    if state is None:
        return False
    with state.lock:
        state.adapters[profile] = ref(adapter)
    return True


def unbind(profile, adapter):
    state = _shared_state()
    if state is None:
        return
    with state.lock:
        adapter_ref = state.adapters.get(profile)
        if adapter_ref is not None and adapter_ref() is adapter:
            del state.adapters[profile]


def connected(profile="default"):
    state = _shared_state()
    if state is None:
        return None
    with state.lock:
        adapter_ref = state.adapters.get(profile)
        if adapter_ref is None:
            return None
        adapter = adapter_ref()
        if adapter is None:
            del state.adapters[profile]
            return None
        return adapter if adapter.is_connected else None
