"""Local diagnostics without API clients, authentication, or network access."""

from importlib.metadata import version

from kix_mcp_server.config import Settings
from kix_mcp_server.context import get_context
from kix_mcp_server.models.diagnostics import ResearchContextInfo, ServerInfo


def server_info() -> ServerInfo:
    """Return local MCP server information. Does not contact or validate KIX."""
    settings = Settings()
    context = get_context()
    return ServerInfo(
        name=settings.name,
        version=version("kix-mcp-server"),
        transport=settings.transport,
        context=None if context is None else ResearchContextInfo(context_id=context.context_id),
    )
