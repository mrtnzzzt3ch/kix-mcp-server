"""Exercise MCP discovery, schema validation and real tool/API composition."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.client import KixClient
from kix_mcp_server.server import create_server

TICKET = {
    "TicketID": 4,
    "TicketNumber": "T4",
    "Title": "Untrusted synthetic title",
    "QueueID": 1,
    "StateID": 1,
    "PriorityID": 3,
    "Queue": "Service Desk",
    "State": "open",
    "Priority": "normal",
}


@pytest.fixture
def configured_api(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "KIX_BASE_URL=https://kix.example.invalid/api/v1\n"
        "KIX_USERNAME=reader\nKIX_PASSWORD=synthetic-password\n"
    )
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path == "/api/v1/auth":
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.url.path.endswith("/tickets"):
            return httpx.Response(200, json={"Ticket": [TICKET]})
        return httpx.Response(200, json={"Ticket": TICKET})

    monkeypatch.setattr(
        "kix_mcp_server.tools.tickets.KixClient",
        lambda settings: KixClient(settings, transport=httpx.MockTransport(handler)),
    )
    return requests


async def test_mcp_ticket_tools_return_projected_data(configured_api):
    async with Client(create_server()) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        for name in ("kix_list_tickets", "kix_get_ticket"):
            assert tools[name].annotations.readOnlyHint is False
            assert tools[name].annotations.destructiveHint is False
            assert tools[name].annotations.openWorldHint is True
            assert "password" not in tools[name].inputSchema["properties"]
        page = await client.call_tool("kix_list_tickets", {"limit": 1})
        ticket = await client.call_tool("kix_get_ticket", {"ticket_id": 4})
    assert page.structured_content["tickets"][0]["ticket_id"] == 4
    assert ticket.structured_content["title"] == TICKET["Title"]
    assert "synthetic-password" not in json.dumps(page.structured_content)
    assert [r.method for r in configured_api] == ["POST", "GET", "DELETE"] * 2


@pytest.mark.parametrize(
    "tool, arguments",
    [
        ("kix_list_tickets", {"limit": 0}),
        ("kix_list_tickets", {"limit": 101}),
        ("kix_list_tickets", {"offset": -1}),
        ("kix_list_tickets", {"limit": True}),
        ("kix_get_ticket", {"ticket_id": "../auth"}),
        ("kix_get_ticket", {"ticket_id": 0}),
        ("kix_get_ticket", {"ticket_id": True}),
    ],
)
async def test_invalid_tool_arguments_cannot_start_auth(configured_api, tool, arguments):
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert configured_api == []


@pytest.mark.parametrize(
    "tool, arguments",
    [
        ("kix_list_tickets", {}),
        ("kix_get_ticket", {"ticket_id": 4}),
    ],
)
async def test_missing_config_is_a_safe_mcp_error(tool, arguments):
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert "configuration is missing or invalid" in result.content[0].text


@pytest.mark.parametrize(
    "tool, arguments",
    [
        ("kix_list_tickets", {}),
        ("kix_get_ticket", {"ticket_id": 4}),
    ],
)
async def test_api_errors_are_safe_at_mcp_boundary(
    configured_api, monkeypatch, tool, arguments, caplog
):
    def handler(request):
        return httpx.Response(403, text="synthetic-password synthetic-token")

    monkeypatch.setattr(
        "kix_mcp_server.tools.tickets.KixClient",
        lambda settings: KixClient(settings, transport=httpx.MockTransport(handler)),
    )
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert "permission was denied" in result.content[0].text
    assert "synthetic-password" not in result.content[0].text + caplog.text
    assert "synthetic-token" not in result.content[0].text + caplog.text


async def test_invalid_config_does_not_leak_password(tmp_path, caplog):
    (tmp_path / ".env").write_text(
        "KIX_BASE_URL=http://synthetic-password@kix.invalid/api/v1\n"
        "KIX_USERNAME=reader\nKIX_PASSWORD=synthetic-password\n"
    )
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_list_tickets", {}, raise_on_error=False)
    assert result.is_error
    assert "synthetic-password" not in result.content[0].text + caplog.text


async def test_startup_and_server_info_never_connect_even_when_configured(configured_api):
    async with Client(create_server()) as client:
        result = await client.call_tool("server_info", {})
    assert result.structured_content["kix_connection"] == "not_checked"
    assert configured_api == []
