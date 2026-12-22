"""Resolve shared desktop state without changing legacy working-directory contracts."""

from pathlib import Path

from kix_mcp_server import workbench_config as config
from kix_mcp_server.api.errors import KixError


def ticket_directory(fallback=Path(".kix-mcp-writes")):
    return fallback if config._active is None else config._active.root / "writes"


def asset_directory(fallback=Path(".kix-mcp-writes/assets")):
    return fallback if config._active is None else config._active.root / "writes/assets"


def link_directory(fallback=Path(".kix-mcp-writes/links")):
    return fallback if config._active is None else config._active.root / "writes/links"


def validate_plan_binding(binding, operation):
    if binding != config.current_binding(operation):
        raise KixError("Local plan binding changed or is missing; no cross-workspace execution.")
