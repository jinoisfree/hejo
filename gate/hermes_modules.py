"""Resolve Hermes modules moved out of tools, until the old runtime is retired."""
from importlib import import_module


_ADDRESSES = {
    "approval": ("approval.gate", "tools.approval"),
    "clarify_gateway": ("approval.clarify_gateway", "tools.clarify_gateway"),
    "slash_confirm": ("approval.slash_confirm", "tools.slash_confirm"),
    "url_safety": ("utils.url_safety", "tools.url_safety"),
}


def import_preferred(preferred, previous):
    try:
        return import_module(preferred)
    except ModuleNotFoundError as error:
        missing = error.name
        if not missing or (missing != preferred and not preferred.startswith(missing + ".")):
            raise
    return import_module(previous)


def load(name):
    return import_preferred(*_ADDRESSES[name])
