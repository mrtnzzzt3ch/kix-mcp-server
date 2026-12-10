"""Explicit connected diagnostic; local server_info remains entirely network-free."""

from fastmcp.exceptions import ToolError

from kix_mcp_server.api.connection import ConnectionClient, unchecked
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.connection import ConnectionReport
from kix_mcp_server.tools.common import load_kix_settings


async def kix_check_connection() -> ConnectionReport:
    """Check five safe ID-only collections using one reader session, at most7 HTTP requests.

    Unlike local server_info this performs network/auth/logout. No startup or import probes.
    Endpoint200, even with a sample, is not proof of individual object or all feature access.
    No IDs/content/credentials/raw remote errors returned; only configured API hostname.
    Probe tickets/assets/contacts/organisations/FAQcategories; never FAQarticle legacy-update
    path, links without bound source, object details, write gates or business writes.
    Shared cooperative30-second probe budget; auth/logout keep own configured timeouts.
    Sequential results are not a snapshot; logout failure is warned on STDERR, not proven by
    authenticated=true (which only describes the session during probes). No automatic repair.
    """
    try:
        settings = load_kix_settings()
    except (ToolError, ValueError, OSError):
        return ConnectionReport(
            status="configuration_invalid",
            checks=unchecked(),
            message="Local reader configuration is missing or invalid.",
        )
    try:
        async with ConnectionClient(settings) as client:
            checks = await client.check_endpoints()
    except KixError as error:
        return ConnectionReport(
            status="connection_failed",
            api_host=settings.base_url.host,
            checks=unchecked(),
            message=str(error),
        )
    except (ValueError, OSError):
        return ConnectionReport(
            status="connection_failed",
            api_host=settings.base_url.host,
            checks=unchecked(),
            message="Local diagnostic transport setup failed.",
        )
    lost = any(c.status == "authentication_failed" for c in checks)
    status = (
        "authentication_failed"
        if lost
        else "ok"
        if all(c.status == "endpoint_ok" for c in checks)
        else "partial"
    )
    return ConnectionReport(
        status=status,
        api_host=settings.base_url.host,
        authenticated=not lost,
        session_cleanup_failed=client.cleanup_failed,
        checks=checks,
    )
