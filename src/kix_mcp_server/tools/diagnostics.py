"""Local diagnostics without API clients, authentication, or network access."""

from importlib.metadata import version

from kix_mcp_server.config import Settings
from kix_mcp_server.context import get_context
from kix_mcp_server.models.diagnostics import ResearchContextInfo, ServerInfo


def server_info() -> ServerInfo:
    """Return local MCP server information. Does not contact or validate KIX."""
    settings = Settings()
    context = get_context()
    from kix_mcp_server import workbench_config

    combined = (
        workbench_config._active is not None and workbench_config._active.allow_desktop_reader
    )
    return ServerInfo(
        name=settings.name,
        version=version("kix-mcp-server"),
        transport=settings.transport,
        context=None
        if context is None
        else ResearchContextInfo(
            context_id=context.context_id,
            mode="combined" if combined else "research",
            business_writes="independent_local_approval_required" if combined else "blocked",
        ),
    )
