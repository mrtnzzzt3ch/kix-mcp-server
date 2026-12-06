"""Lazy reader settings and redacted configuration errors for every domain."""

from fastmcp.exceptions import ToolError
from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings


def safe_reader_error(error: Exception) -> ToolError:
    """Keep controlled API errors; redact local reader validation and filesystem details."""
    if isinstance(error, KixError):
        return ToolError(str(error))
    return ToolError(
        "Local reader configuration or response validation failed. "
        "Check the local reader configuration and supported asset schema; "
        "no write approval is required for this read operation."
    )


def load_kix_settings() -> KixSettings:
    try:
        return KixSettings()
    except (ValidationError, OSError, ValueError):
        raise ToolError(
            "KIX configuration is missing or invalid. Check the local reader configuration."
        ) from None
