"""A deterministic multi-page backend result; no KIX access or backend filter emulator."""

import json

import httpx
from fastmcp import Client

from kix_mcp_server.api.client import KixClient
from kix_mcp_server.server import create_server


async def test_large_search_pages_keep_filter_and_cover_each_ticket_once(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "KIX_BASE_URL=https://example.invalid/api/v1\nKIX_USERNAME=reader\nKIX_PASSWORD=synthetic\n"
    )
    tickets = [
        dict(
            TicketID=i,
            TicketNumber=f"SYN-{i:05}",
            Title="Synthetic",
            QueueID=1,
            StateID=2,
            PriorityID=3,
            Queue="Support",
            State="open",
            Priority="normal",
        )
        for i in range(1, 1002)
    ]
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        assert request.method == "GET" and request.url.path.endswith("/tickets")
        start = int(request.url.params["offset"])
        limit = int(request.url.params["limit"])
        return httpx.Response(200, json={"Ticket": tickets[start : start + limit]})

    monkeypatch.setattr(
        "kix_mcp_server.tools.tickets.KixClient",
        lambda settings: KixClient(settings, transport=httpx.MockTransport(handler)),
    )
    ids = []
    async with Client(create_server()) as client:
        for offset in range(0, 1100, 100):
            result = await client.call_tool(
                "kix_search_tickets",
                {
                    "query": "Synthetic",
                    "owner_id": 1,
                    "created_from": "2026-11-01 00:00:00",
                    "limit": 100,
                    "offset": offset,
                },
            )
            data = result.structured_content
            assert data["count"] == (100 if offset < 1000 else 1)
            ids.extend(t["ticket_id"] for t in data["tickets"])
    assert ids == list(range(1, 1002))
    gets = [request for request in requests if request.method == "GET"]
    assert len(gets) == 11
    assert len({request.url.params["search"] for request in gets}) == 1
    assert all(request.url.params["sort"] == "Ticket.TicketID:numeric" for request in gets)
    conditions = json.loads(gets[0].url.params["search"])["Ticket"]
    assert {"Field": "OwnerID", "Operator": "EQ", "Value": 1} in conditions["AND"]
    assert {
        "Field": "CreateTime",
        "Operator": "GTE",
        "Value": "2026-11-01 00:00:00",
        "Type": "DATETIME",
    } in conditions["AND"]
