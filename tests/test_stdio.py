"""Exercise actual child processes through the MCP STDIO transport."""

import sys
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport


@pytest.mark.parametrize("entrypoint", ["module", "console"])
async def test_stdio_initialize_discover_and_call(entrypoint):
    command = sys.executable
    args = ["-m", "kix_mcp_server"]
    if entrypoint == "console":
        command = str(Path(sys.executable).with_name("kix-mcp-server"))
        args = []
    transport = StdioTransport(command=command, args=args, keep_alive=False)
    async with Client(transport, timeout=15) as client:
        assert await client.ping()
        assert [tool.name for tool in await client.list_tools()] == [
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
        result = await client.call_tool("server_info", {})
        assert result.is_error is False
        assert result.structured_content["status"] == "ready"
        assert result.structured_content["kix_connection"] == "not_checked"
        assert result.structured_content["transport"] == "stdio"

        for name, arguments in (
            (
                "kix_prepare_ticket",
                {
                    "title": "Synthetic",
                    "body": "Synthetic note",
                    "queue_id": 1,
                    "state_id": 2,
                    "priority_id": 3,
                    "type_id": 1,
                },
            ),
            ("kix_create_ticket", {"plan_id": "a" * 32, "sha256": "b" * 64}),
            (
                "kix_prepare_ticket_note",
                {"ticket_id": 1, "subject": "Synthetic", "body": "Synthetic"},
            ),
            ("kix_add_ticket_note", {"plan_id": "a" * 32, "sha256": "b" * 64}),
            ("kix_prepare_ticket_state", {"ticket_id": 1, "state_id": 2}),
            ("kix_set_ticket_state", {"plan_id": "a" * 32, "sha256": "b" * 64}),
        ):
            disabled = await client.call_tool(name, arguments, raise_on_error=False)
            assert disabled.is_error
            assert "disabled locally" in disabled.content[0].text

        for name, arguments in (
            ("kix_list_assets", {}),
            ("kix_search_assets", {"query": "synthetic"}),
            ("kix_get_asset", {"asset_id": 1}),
        ):
            missing = await client.call_tool(name, arguments, raise_on_error=False)
            assert missing.is_error
            assert "configuration is missing or invalid" in missing.content[0].text

        for name, arguments in (
            ("kix_get_asset_schema", {"class_id": 4}),
            ("kix_get_asset_attributes", {"asset_id": 1}),
            (
                "kix_prepare_asset",
                {
                    "class_id": 4,
                    "name": "Synthetic",
                    "deployment_state_id": 16,
                    "incident_state_id": 1,
                    "attributes": {},
                },
            ),
            ("kix_prepare_asset_update", {"asset_id": 1, "name": "Synthetic"}),
            ("kix_create_asset", {"plan_id": "a" * 32, "sha256": "b" * 64}),
            ("kix_update_asset", {"plan_id": "a" * 32, "sha256": "b" * 64}),
        ):
            disabled = await client.call_tool(name, arguments, raise_on_error=False)
            assert disabled.is_error
            assert "disabled locally" in disabled.content[0].text


async def test_contact_stdio_validation_and_privacy_gate():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        for name, arguments in (
            ("kix_list_contacts", {"include_email": True}),
            ("kix_search_contacts", {"query": "synthetic", "include_email": True}),
            ("kix_get_contact", {"contact_id": 1, "include_email": True}),
            ("kix_get_ticket_contact", {"ticket_id": 1, "include_email": True}),
        ):
            result = await client.call_tool(name, arguments, raise_on_error=False)
            assert result.is_error and "disabled locally" in result.content[0].text


async def test_organisation_stdio_calls_without_reader_configuration():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        for name, args in (
            ("kix_list_organisations", {}),
            ("kix_search_organisations", {"number": "0001"}),
            ("kix_get_organisation", {"organisation_id": 1}),
            ("kix_get_contact_organisations", {"contact_id": 1}),
        ):
            result = await client.call_tool(name, args, raise_on_error=False)
            assert result.is_error and "configuration" in result.content[0].text


async def test_link_stdio_calls_without_reader_configuration():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        for name, args in (
            ("kix_list_ticket_asset_links", {"ticket_id": 1}),
            ("kix_list_asset_ticket_links", {"asset_id": 2}),
        ):
            r = await client.call_tool(name, args, raise_on_error=False)
            assert r.is_error and "configuration" in r.content[0].text


async def test_faq_stdio_disabled_without_credentials_or_network():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        attachment = await client.call_tool(
            "kix_list_ticket_article_attachments",
            {"ticket_id": 1, "article_id": 1},
            raise_on_error=False,
        )
        assert attachment.is_error and "disabled locally" in attachment.content[0].text
        for name, args in (
            ("kix_list_faq_articles", {}),
            ("kix_search_faq_articles", {"query": "synthetic"}),
            ("kix_get_faq_article", {"article_id": 1}),
        ):
            r = await client.call_tool(name, args, raise_on_error=False)
            assert r.is_error and "disabled locally" in r.content[0].text


async def test_faq_category_stdio_without_reader_configuration():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        for name, args in (
            ("kix_list_faq_categories", {}),
            ("kix_get_faq_category", {"category_id": 2}),
        ):
            r = await client.call_tool(name, args, raise_on_error=False)
            assert r.is_error and "configuration" in r.content[0].text


async def test_connection_diagnostic_stdio_without_configuration():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        r = await client.call_tool("kix_check_connection", {})
        assert r.structured_content["status"] == "configuration_invalid"
        assert all(x["status"] == "not_checked" for x in r.structured_content["checks"])


async def test_customer_search_stdio_validation_and_discovery():
    transport = StdioTransport(
        command=sys.executable, args=["-m", "kix_mcp_server"], keep_alive=False
    )
    async with Client(transport, timeout=15) as client:
        tools = {t.name: t for t in await client.list_tools()}
        props = tools["kix_search_tickets"].inputSchema["properties"]
        assert {"contact_id", "organisation_id"} <= set(props)
        r = await client.call_tool("kix_search_tickets", {"contact_id": True}, raise_on_error=False)
        assert r.is_error
