"""Process-local transport registration shared by all hejo plugin imports."""

from contextvars import ContextVar
import logging
import sys
from threading import RLock
from types import ModuleType
from weakref import ref

_NAME = "_hermes_hejo_gate_registrations"
_VERSION = 1
_GENERATION = object()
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


def available():
    if sys.modules.get(_NAME) is not _state or getattr(_state, "version", None) != _VERSION:
        log.warning("hejo_registry_version_mismatch")
        return False
    return getattr(sys.modules.get(__name__), "_GENERATION", None) is _GENERATION


def bind(profile, adapter):
    if not available():
        return False
    with _state.lock:
        _state.adapters[profile] = (__name__, _GENERATION, ref(adapter))
    return True


def unbind(profile, adapter):
    if getattr(_state, "version", None) != _VERSION:
        return
    with _state.lock:
        entry = _state.adapters.get(profile)
        if entry is not None and entry[2]() is adapter:
            del _state.adapters[profile]


def connected(profile="default"):
    if not available():
        return None
    with _state.lock:
        entry = _state.adapters.get(profile)
        if entry is None:
            return None
        module_name, generation, adapter_ref = entry
        adapter = adapter_ref()
        if adapter is None or getattr(sys.modules.get(module_name), "_GENERATION", None) is not generation:
            del _state.adapters[profile]
            return None
        return adapter if adapter.is_connected else None
