"""Claude Desktop entry: one in-memory research reader, no configuration files."""

import os
import re
import sys

from kix_mcp_server.config import Settings
from kix_mcp_server.context import ContextConfigurationError, bind_desktop_reader
from kix_mcp_server.server import create_server

DESKTOP_MODULES = (
    "connection",
    "tickets",
    "ticket_history",
    "assets",
    "contacts",
    "organisations",
    "ticket_asset_links",
    "faq_categories",
)


def bootstrap():
    """Capture host input once; credentials are validated lazily by existing settings."""
    captured = {
        key.removeprefix("KIX_DESKTOP_"): os.environ.pop(key)
        for key in tuple(os.environ)
        if key.startswith("KIX_DESKTOP_")
    }
    label = captured.get("CONTEXT", "desktop")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", label):
        raise ContextConfigurationError("Invalid desktop research context identifier.")
    values = tuple(
        ("kix_" + key.lower(), captured[key])
        for key in ("BASE_URL", "USERNAME", "PASSWORD")
        if key in captured
    )
    bind_desktop_reader(label, values)
    return create_server(modules=DESKTOP_MODULES)


def main() -> None:
    try:
        server = bootstrap()
    except ContextConfigurationError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2) from None
    server.run(transport=Settings().transport, show_banner=False)
