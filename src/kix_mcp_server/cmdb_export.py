"""Lazy compatibility entrypoint; the systemanalyse example is not bundled with the server."""

from kix_mcp_server.cmdb_contracts import parse_model as parse_model
from kix_mcp_server.cmdb_intake import IntakeError


def export_systemanalyse(raw: bytes, review_raw: bytes):
    try:
        from kix_systemanalyse_adapter.adapter import export_systemanalyse as convert
    except ImportError:
        raise IntakeError(
            "Optional kix-systemanalyse-adapter is not installed or unavailable; "
            "install the separate compatibility example explicitly. No KIX request made."
        ) from None
    return convert(raw, review_raw)
