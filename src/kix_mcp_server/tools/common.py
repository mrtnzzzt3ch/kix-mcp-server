"""Lazy reader settings and redacted configuration errors for every domain."""

from fastmcp.exceptions import ToolError
from pydantic import ValidationError

from kix_mcp_server.config import KixSettings


def load_kix_settings() -> KixSettings:
    try:
        return KixSettings()
    except (ValidationError, OSError, ValueError):
        raise ToolError(
            "KIX configuration is missing or invalid. Check the local reader configuration."
        ) from None
