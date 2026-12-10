"""One-shot setup check using the installed native STDIO entry point."""

import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from pydantic_settings import SettingsError

from kix_mcp_server.api.http import HTML_DENIAL
from kix_mcp_server.cmdb_profile import load_cmdb_profile
from kix_mcp_server.config import KixSettings
from kix_mcp_server.context import ContextConfigurationError, get_context
from kix_mcp_server.models.connection import ConnectionReport
from kix_mcp_server.models.diagnostics import ServerInfo
from kix_mcp_server.module_config import ModuleConfigurationError, selected_modules


async def probe_stdio(report, env, live):
    from mcp.shared.exceptions import McpError

    try:
        from fastmcp import Client
        from fastmcp.client.transports import StdioTransport
        from fastmcp.exceptions import ToolError

        with open(os.devnull, "w") as log:
            transport = StdioTransport(
                command=sys.executable,
                args=["-I", "-m", "kix_mcp_server"],
                env=env | {"KIX_MCP_MODULES": '["connection"]'},
                cwd=str(Path.cwd()),
                keep_alive=False,
                log_file=log,
            )
            # Login, probes and logout have separate budgets in the server. Keep
            # enough headroom for cleanup even with the longest supported timeouts.
            async with asyncio.timeout(240), Client(transport, timeout=210) as client:
                info = ServerInfo.model_validate(
                    (await client.call_tool("server_info", {})).structured_content
                )
                report["stdio"] = info.model_dump(include={"status", "version", "transport"})
                if live:
                    report["checked_at_utc"] = datetime.now(UTC).isoformat(timespec="seconds")
                    try:
                        result = await client.call_tool("kix_check_connection", {})
                    except ToolError as exc:
                        raise ValueError("Reader diagnostic failed") from exc
                    return ConnectionReport.model_validate(result.structured_content)
    except (McpError, OSError, RuntimeError, SettingsError, ValueError, ExceptionGroup):
        if report["stdio"]["status"] != "ready":
            report["stdio"] = {"status": "failed"}
            report["status"] = "stdio_failed"
            report["next_step"] = "Check the native installation and private working directory."
        else:
            report["connection"] = {"status": "diagnostic_failed"}
            report["status"] = "diagnostic_failed"
            report["next_step"] = "Check the local reader setup and KIX connectivity."
    return None


def summarize_connection(report, connection):
    checks = {check.name: check.status for check in connection.checks}
    messages = [connection.message, *(check.message for check in connection.checks)]
    report["connection"] = {
        "status": connection.status,
        "api_host": connection.api_host,
        "authenticated": connection.authenticated,
        "tickets": checks.get("tickets", "not_checked"),
        "assets": checks.get("assets", "not_checked"),
    }
    if HTML_DENIAL in messages:
        report["connection"]["hint"] = "possible_http_gateway_denial"
    if connection.session_cleanup_failed:
        report["connection"]["warning"] = "session_cleanup_failed"
    if connection.authenticated and all(
        checks.get(name) == "endpoint_ok" for name in ("tickets", "assets")
    ):
        report["status"] = "read_ready"
        report["next_step"] = "Use server_info in your MCP client, then read one known test object."
    elif HTML_DENIAL in messages:
        report["status"] = "possible_http_gateway_denial"
        report["next_step"] = (
            "Send this report to the KIX access operator to check the HTTP proxy or WAF."
        )
    else:
        report["status"] = "read_blocked"
        report["next_step"] = connection.message or (
            "Ask the KIX access operator to check the listed collection results."
        )


def setup_check(profile_path: Path | None, *, live: bool) -> int:
    keys = {"KIX_MCP_CONTEXT_DIR"}
    if live:
        keys.update(("KIX_BASE_URL", "KIX_USERNAME", "KIX_PASSWORD", "KIX_TIMEOUT"))
    env = {key: os.environ[key] for key in keys if key in os.environ}
    selected = profile_path or os.environ.get("KIX_CMDB_PROFILE")
    report = {
        "status": "local_ready",
        "profile": {"status": "not_selected"},
        "stdio": {"status": "not_checked"},
        "connection": {"status": "not_checked"},
        "next_step": "Run the same check with --live once the KIX reader is configured.",
    }
    try:
        modules = selected_modules()
        if live and "connection" not in modules:
            raise ModuleConfigurationError("The configured module selection omits connection.")
        if selected is not None:
            path = profile_path.absolute() if profile_path is not None else Path(selected)
            if get_context() is not None:
                raise ContextConfigurationError("Choose one native reader policy source.")
            profile = load_cmdb_profile(path)
            report["profile"] = {"status": "valid", "class_count": len(profile.classes)}
            env["KIX_CMDB_PROFILE"] = str(path)
            if live:
                profile.check_target(KixSettings().base_url)
                env["KIX_BASE_URL"] = str(profile.base_url)
    except ContextConfigurationError as error:
        report["status"] = "invalid_profile"
        report["next_step"] = str(error)
    except ModuleConfigurationError as error:
        report["status"] = "module_configuration_invalid"
        report["next_step"] = str(error)
    except (ValueError, OSError, SettingsError):
        report["status"] = "reader_configuration_invalid"
        report["next_step"] = "Configure the private reader login, password and HTTPS API address."
    else:
        connection = asyncio.run(probe_stdio(report, env, live))
        if connection is not None:
            summarize_connection(report, connection)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] in ("local_ready", "read_ready") else 2
