"""Local diagnostics without API clients, authentication, or network access."""

from importlib.metadata import version

from kix_mcp_server.config import Settings
from kix_mcp_server.models.diagnostics import ServerInfo


def server_info() -> ServerInfo:
    """Return local MCP server information. Does not contact or validate KIX."""
    settings = Settings()
    return ServerInfo(
        name=settings.name,
        version=version("kix-mcp-server"),
        transport=settings.transport,
    )
