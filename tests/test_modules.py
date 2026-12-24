"""Explicit module profiles affect tool availability, never KIX permissions or gates."""

import subprocess
import sys

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from kix_mcp_server.server import create_server, main


async def names(**kwargs):
    async with Client(create_server(**kwargs)) as client:
        return [tool.name for tool in await client.list_tools()]


async def test_empty_profile_has_only_local_diagnostics():
    async with Client(create_server(modules=())) as client:
        assert [t.name for t in await client.list_tools()] == ["server_info"]
        result = await client.call_tool("server_info", {})
        assert not result.is_error and result.structured_content["status"] == "ready"
        denied = await client.call_tool("kix_list_tickets", {}, raise_on_error=False)
        assert denied.is_error


async def test_read_profile_does_not_add_writes_or_extra_domains():
    chosen = await names(modules=("assets", "tickets"))
    assert chosen == [
        "server_info",
        "kix_list_tickets",
        "kix_get_ticket",
        "kix_search_tickets",
        "kix_list_ticket_articles",
        "kix_list_ticket_catalogs",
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
    ]


async def test_process_environment_selects_modules(monkeypatch):
    monkeypatch.setenv("KIX_MCP_MODULES", '["faq_categories"]')
    assert await names() == ["server_info", "kix_list_faq_categories", "kix_get_faq_category"]
    assert await names(modules=()) == ["server_info"]


@pytest.mark.parametrize(
    "raw",
    [
        "PRIVATE",
        "null",
        "{}",
        '"tickets"',
        '["PRIVATE"]',
        '["tickets","tickets"]',
        "[1]",
        "[true]",
        "[null]",
        '["tickets"]' * 2,
    ],
)
def test_invalid_profile_main_is_redacted_and_never_starts_transport(monkeypatch, capsys, raw):
    monkeypatch.setenv("KIX_MCP_MODULES", raw)
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    output = capsys.readouterr()
    assert output.out == "" and "Invalid KIX_MCP_MODULES" in output.err
    assert "PRIVATE" not in output.err and "Traceback" not in output.err


def test_empty_profile_imports_only_diagnostics_tool_in_fresh_process():
    script = """
import sys
from kix_mcp_server.server import create_server
create_server(modules=())
tools = {n for n in sys.modules if n.startswith('kix_mcp_server.tools.')}
assert tools == {'kix_mcp_server.tools.diagnostics'}
blocked = ('kix_mcp_server.api.', 'kix_mcp_server.seed.', 'kix_systemanalyse_adapter')
assert not any(n.startswith(blocked) for n in sys.modules)
"""
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, timeout=20
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


async def test_actual_stdio_process_with_minimal_profile():
    transport = StdioTransport(
        command=sys.executable,
        args=["-m", "kix_mcp_server"],
        env={"KIX_MCP_MODULES": "[]"},
        keep_alive=False,
    )
    async with Client(transport, timeout=15) as client:
        assert [t.name for t in await client.list_tools()] == ["server_info"]
        assert not (await client.call_tool("server_info", {})).is_error
        assert (await client.call_tool("kix_create_asset", {}, raise_on_error=False)).is_error


MODULE_TOOLS = {
    "connection": ["kix_check_connection"],
    "tickets": [
        "kix_list_tickets",
        "kix_get_ticket",
        "kix_search_tickets",
        "kix_list_ticket_articles",
        "kix_list_ticket_catalogs",
    ],
    "ticket_attachments": ["kix_list_ticket_article_attachments"],
    "ticket_history": ["kix_list_ticket_history", "kix_get_ticket_timeline"],
    "assets": [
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
    ],
    "contacts": [
        "kix_list_contacts",
        "kix_search_contacts",
        "kix_get_contact",
        "kix_get_ticket_contact",
    ],
    "organisations": [
        "kix_list_organisations",
        "kix_search_organisations",
        "kix_get_organisation",
        "kix_get_contact_organisations",
    ],
    "ticket_asset_links": ["kix_list_ticket_asset_links", "kix_list_asset_ticket_links"],
    "faq": ["kix_list_faq_articles", "kix_search_faq_articles", "kix_get_faq_article"],
    "faq_categories": ["kix_list_faq_categories", "kix_get_faq_category"],
    "ticket_create": ["kix_prepare_ticket", "kix_create_ticket"],
    "ticket_notes": ["kix_prepare_ticket_note", "kix_add_ticket_note"],
    "ticket_states": ["kix_prepare_ticket_state", "kix_set_ticket_state"],
    "asset_create": ["kix_validate_asset", "kix_prepare_asset", "kix_create_asset"],
    "asset_update": ["kix_validate_asset_update", "kix_prepare_asset_update", "kix_update_asset"],
}
OPT_IN_MODULE_TOOLS = {
    "asset_links": ["kix_list_asset_relations"],
    "link_writes": [
        "kix_prepare_link",
        "kix_create_link",
        "kix_prepare_link_removal",
        "kix_remove_link",
    ],
    "ticket_fields": ["kix_prepare_ticket_fields", "kix_set_ticket_fields"],
}


async def test_opt_in_modules_only_with_explicit_selection():
    defaults = await names()
    for module, tools in OPT_IN_MODULE_TOOLS.items():
        assert not set(tools) & set(defaults)
        assert await names(modules=(module,)) == ["server_info", *tools]
    every = tuple(MODULE_TOOLS) + tuple(OPT_IN_MODULE_TOOLS)
    assert len(every) == 18 and len(await names(modules=every)) == len(defaults) + 7


@pytest.mark.parametrize("module", MODULE_TOOLS)
async def test_each_module_has_only_its_documented_tools_and_keeps_contract(module):
    async with Client(create_server()) as client:
        defaults = {tool.name: tool for tool in await client.list_tools()}
    async with Client(create_server(modules=(module,))) as client:
        tools = await client.list_tools()
        assert [t.name for t in tools] == ["server_info", *MODULE_TOOLS[module]]
        for tool in tools:
            assert tool.inputSchema == defaults[tool.name].inputSchema
            assert tool.annotations == defaults[tool.name].annotations
            assert tool.description == defaults[tool.name].description


async def test_configuration_does_not_read_dotenv_or_reader_credentials(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("KIX_MCP_MODULES=PRIVATE\nKIX_PASSWORD=PRIVATE\n")
    monkeypatch.setattr("kix_mcp_server.config.KixSettings", lambda: pytest.fail("No credentials"))
    assert len(await names()) == 48
    monkeypatch.setenv("KIX_MCP_MODULES", "PRIVATE")
    assert await names(modules=()) == ["server_info"]


@pytest.mark.parametrize(
    "value", [("PRIVATE",), ("tickets", "tickets"), tuple(["tickets"] * 16), "tickets", (1,)]
)
def test_invalid_python_selection_is_redacted(value):
    from kix_mcp_server.module_config import ModuleConfigurationError

    with pytest.raises(ModuleConfigurationError, match="Invalid KIX_MCP_MODULES") as error:
        create_server(modules=value)
    assert "PRIVATE" not in str(error.value)


def test_registry_is_complete_and_settings_are_frozen():
    from pydantic import ValidationError

    from kix_mcp_server.module_config import ModuleSettings
    from kix_mcp_server.modules import DEFAULT_MODULES, TOOL_GROUPS

    assert set(DEFAULT_MODULES) == set(MODULE_TOOLS)
    assert {g.name for g in TOOL_GROUPS} == set(DEFAULT_MODULES) | set(OPT_IN_MODULE_TOOLS)
    assert not set(DEFAULT_MODULES) & set(OPT_IN_MODULE_TOOLS)
    all_tools = [name for group in TOOL_GROUPS for name in group.tools]
    assert len(all_tools) == len(set(all_tools)) == 54
    defaults = [name for g in TOOL_GROUPS if g.name in DEFAULT_MODULES for name in g.tools]
    assert len(defaults) == 47
    with pytest.raises(ValidationError):
        ModuleSettings().modules = ()


async def test_selecting_modules_does_not_enable_writes_or_legacy_get_gates():
    from test_asset_writes import CREATE, UPDATE
    from test_mcp_creation import ARGS

    selected = ("ticket_create", "asset_create", "asset_update", "faq", "ticket_attachments")
    async with Client(create_server(modules=selected)) as client:
        for name, args in (
            ("kix_prepare_ticket", ARGS),
            ("kix_prepare_asset", CREATE),
            ("kix_prepare_asset_update", UPDATE),
            ("kix_list_faq_articles", {}),
            ("kix_list_ticket_article_attachments", {"ticket_id": 1, "article_id": 1}),
        ):
            result = await client.call_tool(name, args, raise_on_error=False)
            assert result.is_error
            assert "disabled" in result.content[0].text.lower()


def test_actual_invalid_startup_has_no_traceback_or_stdout(monkeypatch):
    import os

    env = dict(os.environ, KIX_MCP_MODULES='["PRIVATE"]')
    result = subprocess.run(
        [sys.executable, "-m", "kix_mcp_server"],
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 2 and result.stdout == ""
    assert "Invalid KIX_MCP_MODULES" in result.stderr
    assert "PRIVATE" not in result.stderr and "Traceback" not in result.stderr


def test_excessively_nested_json_is_redacted(monkeypatch):
    from kix_mcp_server.module_config import ModuleConfigurationError

    monkeypatch.setenv("KIX_MCP_MODULES", "[" * 1200 + "]" * 1200)
    with pytest.raises(ModuleConfigurationError, match="Invalid KIX_MCP_MODULES"):
        create_server()
