"""End-to-end in-memory MCP contracts for the research tools."""

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.client import KixClient
from kix_mcp_server.server import create_server

TICKET = {
    "TicketID": 1,
    "TicketNumber": "T1",
    "Title": "Synthetic ticket",
    "QueueID": 1,
    "StateID": 2,
    "PriorityID": 3,
    "Queue": "Support",
    "State": "open",
    "Priority": "normal",
}
ARTICLE = {
    "ArticleID": 7,
    "TicketID": 1,
    "CreateTime": "2026-11-27 12:00:00",
    "Subject": "Synthetic",
    "Body": "Synthetic communication",
    "MimeType": "text/plain",
    "CustomerVisible": 0,
}


@pytest.fixture
def configured_research(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "KIX_BASE_URL=https://kix.example.invalid/api/v1\n"
        "KIX_USERNAME=reader\nKIX_PASSWORD=synthetic-password\n"
    )
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.url.path.endswith("/articles"):
            return httpx.Response(200, json={"Article": [ARTICLE]})
        return httpx.Response(200, json={"Ticket": [TICKET]})

    monkeypatch.setattr(
        "kix_mcp_server.tools.tickets.KixClient",
        lambda settings: KixClient(settings, transport=httpx.MockTransport(handler)),
    )
    return requests


async def test_search_then_article_read_via_mcp(configured_research):
    async with Client(create_server()) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        for name in ("kix_search_tickets", "kix_list_ticket_articles"):
            assert tools[name].annotations.readOnlyHint is False
            assert tools[name].annotations.destructiveHint is False
            assert tools[name].annotations.openWorldHint is True
        result = await client.call_tool(
            "kix_search_tickets", {"query": "Synthetic", "state": "open"}
        )
        assert result.structured_content["tickets"][0]["state_name"] == "open"
        articles = await client.call_tool("kix_list_ticket_articles", {"ticket_id": 1})
        assert articles.structured_content["articles"][0]["body"] == "Synthetic communication"
    assert [r.method for r in configured_research] == ["POST", "GET", "DELETE"] * 2


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("kix_search_tickets", {}),
        ("kix_search_tickets", {"query": " "}),
        ("kix_search_tickets", {"query": "x", "limit": 101}),
        ("kix_search_tickets", {"queue": "q", "queue_id": 1}),
        ("kix_search_tickets", {"state": "s", "state_id": 1}),
        ("kix_search_tickets", {"query": "x", "queue_id": True}),
        ("kix_search_tickets", {"query": "x", "search": {"Ticket": {}}}),
        ("kix_list_ticket_articles", {"ticket_id": 0}),
        ("kix_list_ticket_articles", {"ticket_id": 1, "limit": 21}),
        ("kix_list_ticket_articles", {"ticket_id": 1, "max_body_chars": 20001}),
        ("kix_list_ticket_articles", {"ticket_id": 1, "offset": -1}),
    ],
)
async def test_invalid_research_arguments_make_no_http_requests(
    configured_research, tool, arguments
):
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert configured_research == []


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("kix_search_tickets", {"query": "x"}),
        ("kix_list_ticket_articles", {"ticket_id": 1}),
    ],
)
async def test_research_without_config_returns_safe_error(tool, arguments):
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert "configuration is missing or invalid" in result.content[0].text


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("kix_search_tickets", {"query": "x"}),
        ("kix_list_ticket_articles", {"ticket_id": 1}),
    ],
)
async def test_research_permission_error_is_sanitized(
    configured_research, monkeypatch, tool, arguments, caplog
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
