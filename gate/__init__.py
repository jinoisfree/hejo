"""Hermes platform plugin entry point."""
import importlib.util
from functools import partial


def check_requirements():
    return all(importlib.util.find_spec(name) is not None for name in ("aiohttp", "jsonschema"))


def create_adapter(config, *, project_assignment_enabled=False):
    from .adapter import HejoAdapter
    return HejoAdapter(config, project_assignment_enabled=project_assignment_enabled)


def apply_yaml_config(yaml_cfg, platform_cfg):
    from gateway.platforms._shared import apply_yaml_bridge
    return apply_yaml_bridge(
        platform_cfg.get("extra", {}),
        [("allowed_users", "HEJO_ALLOWED_USERS", "csv")],
    )


def parse_target(ref):
    from .files import EMPLOYEE, ID
    # Room targets start a new thread; neither form accepts filesystem paths.
    valid = ID.fullmatch(ref[5:]) if ref.startswith('room:') else EMPLOYEE.fullmatch(ref)
    return (ref, None) if valid else None


def register(ctx):
    from .telegram import attach_telegram
    assignment_enabled = False
    ctx.register_platform_handler("telegram", attach_telegram)
    if callable(getattr(ctx, "register_middleware", None)):
        from .project_turn import add_project_choices
        ctx.register_middleware("llm_request", add_project_choices)
        if callable(getattr(ctx, "register_tool", None)):
            from .project_report import register_report_tool
            from .project_assignment import register_assignment_tool
            register_report_tool(ctx)
            assignment_enabled = register_assignment_tool(ctx)
    ctx.register_platform(
        name="hejo", label="hejo",
        adapter_factory=partial(create_adapter, project_assignment_enabled=assignment_enabled),
        check_fn=check_requirements, allowed_users_env="HEJO_ALLOWED_USERS",
        apply_yaml_config_fn=apply_yaml_config,
        is_connected=lambda config: config.enabled,
        max_message_length=65536,
        cron_deliver_env_var="HEJO_DELIVERY_TARGET",
        parse_target_ref_fn=parse_target,
        validate_target_ref_fn=lambda ref: parse_target(ref) is not None,
    )
