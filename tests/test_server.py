"""Contract tests for local diagnostics and MCP tool discovery."""

import socket
from importlib.metadata import version

import pytest
from fastmcp import Client
from pydantic import ValidationError

from kix_mcp_server.config import Settings
from kix_mcp_server.server import create_server, main
from kix_mcp_server.tools.diagnostics import server_info


def test_diagnostics_report_local_status_without_network(monkeypatch):
    def reject_network(*args, **kwargs):
        pytest.fail("Local diagnostics must not open network connections")

    monkeypatch.setattr(socket.socket, "connect", reject_network)
    monkeypatch.setattr(socket, "getaddrinfo", reject_network)
    result = server_info()
    assert result.model_dump() == {
        "name": "kix-mcp-server",
        "version": version("kix-mcp-server"),
        "status": "ready",
        "transport": "stdio",
        "kix_connection": "not_checked",
    }


def test_settings_reject_other_transports():
    with pytest.raises(ValidationError):
        Settings(transport="http")


def test_settings_are_immutable():
    with pytest.raises(ValidationError):
        Settings().transport = "http"


async def test_mcp_exposes_diagnostics_and_ticket_reads():
    async with Client(create_server()) as client:
        tools = await client.list_tools()
        assert [tool.name for tool in tools] == [
            "server_info",
            "kix_check_connection",
            "kix_list_tickets",
            "kix_get_ticket",
            "kix_search_tickets",
            "kix_list_ticket_articles",
            "kix_list_ticket_catalogs",
            "kix_list_ticket_article_attachments",
            "kix_list_ticket_history",
            "kix_get_ticket_timeline",
            "kix_list_assets",
            "kix_search_assets",
            "kix_get_asset",
            "kix_get_asset_schema",
            "kix_get_asset_attributes",
            "kix_list_asset_classes",
            "kix_list_asset_deployment_states",
            "kix_list_asset_incident_states",
            "kix_list_asset_field_choices",
            "kix_identify_asset",
            "kix_identify_asset_by_number",
            "kix_list_contacts",
            "kix_search_contacts",
            "kix_get_contact",
            "kix_get_ticket_contact",
            "kix_list_organisations",
            "kix_search_organisations",
            "kix_get_organisation",
            "kix_get_contact_organisations",
            "kix_list_ticket_asset_links",
            "kix_list_asset_ticket_links",
            "kix_list_faq_articles",
            "kix_search_faq_articles",
            "kix_get_faq_article",
            "kix_list_faq_categories",
            "kix_get_faq_category",
            "kix_prepare_ticket",
            "kix_create_ticket",
            "kix_prepare_ticket_note",
            "kix_add_ticket_note",
            "kix_prepare_ticket_state",
            "kix_set_ticket_state",
            "kix_validate_asset",
            "kix_validate_asset_update",
            "kix_prepare_asset",
            "kix_create_asset",
            "kix_prepare_asset_update",
            "kix_update_asset",
        ]
        tool = tools[0]
        assert not tool.inputSchema.get("required")
        assert tool.annotations.readOnlyHint is True
        assert tool.annotations.openWorldHint is False
        result = await client.call_tool("server_info", {})
        assert result.is_error is False
        assert result.structured_content == server_info().model_dump()
        assert await client.list_resources() == []
        assert await client.list_prompts() == []


async def test_unknown_tool_is_rejected():
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_write", {}, raise_on_error=False)
        assert result.is_error is True


def test_main_explicitly_selects_stdio(monkeypatch):
    calls = []

    class RecordingServer:
        def run(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr("kix_mcp_server.server.create_server", RecordingServer)
    main()
    assert calls == [{"transport": "stdio", "show_banner": False}]


def test_settings_reject_unknown_configuration():
    with pytest.raises(ValidationError):
        Settings(kix_url="https://example.invalid")


def test_python_module_entrypoint(monkeypatch):
    import runpy

    calls = []
    monkeypatch.setattr("kix_mcp_server.server.main", lambda: calls.append(True))
    runpy.run_module("kix_mcp_server", run_name="__main__")
    assert calls == [True]


def test_diagnostics_do_not_claim_kix_connectivity(monkeypatch):
    monkeypatch.setenv("KIX_URL", "https://example.invalid")
    assert server_info().kix_connection == "not_checked"
