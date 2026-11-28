"""Current ticket contact/organisation filters; not inferred membership or actor identity."""

import json

import httpx
import pytest
from fastmcp import Client
from pydantic import ValidationError

from kix_mcp_server.models.search import TicketSearch
from kix_mcp_server.server import create_server


@pytest.mark.parametrize(
    "args,fields",
    [
        ({"contact_id": 7}, {"ContactID": 7}),
        ({"organisation_id": 8}, {"OrganisationID": 8}),
        ({"contact_id": 7, "organisation_id": 8}, {"ContactID": 7, "OrganisationID": 8}),
    ],
)
def test_exact_numeric_customer_conditions(args, fields):
    search = TicketSearch(**args).to_search()["Ticket"]["AND"]
    assert {x["Field"]: x["Value"] for x in search} == fields
    assert all(x["Operator"] == "EQ" and x["Type"] == "NUMERIC" for x in search)


@pytest.mark.parametrize("field", ["contact_id", "organisation_id"])
@pytest.mark.parametrize("value", [0, -1, True, "7", 1.5])
def test_invalid_customer_ids(field, value):
    with pytest.raises(ValidationError):
        TicketSearch(**{field: value})


async def test_customer_context_through_mcp_without_contact_or_org_lookups(monkeypatch):
    from kix_mcp_server.api.client import KixClient

    requests = []

    def handler(r):
        requests.append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        assert r.url.path.endswith("/tickets")
        return httpx.Response(200, json={"Ticket": []})

    monkeypatch.setattr(
        "kix_mcp_server.tools.tickets.KixClient",
        lambda s: KixClient(s, transport=httpx.MockTransport(handler)),
    )
    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    args = dict(
        contact_id=7,
        organisation_id=8,
        ticket_number="0001",
        owner_id=1,
        state_id=2,
        query="Synthetic",
        created_from="2026-11-01 00:00:00",
        limit=5,
        offset=10,
    )
    async with Client(create_server()) as c:
        tools = {t.name: t for t in await c.list_tools()}
        assert {"contact_id", "organisation_id"} <= set(
            tools["kix_search_tickets"].inputSchema["properties"]
        )
        p = (await c.call_tool("kix_search_tickets", args)).structured_content
        assert p == {"tickets": [], "count": 0, "limit": 5, "offset": 10}
    assert [r.method for r in requests] == ["POST", "GET", "DELETE"]
    conditions = json.loads(requests[1].url.params["search"])["Ticket"]
    rows = {x["Field"]: x for x in conditions["AND"]}
    assert rows["ContactID"] == {
        "Field": "ContactID",
        "Operator": "EQ",
        "Type": "NUMERIC",
        "Value": 7,
    }
    assert rows["OrganisationID"] == {
        "Field": "OrganisationID",
        "Operator": "EQ",
        "Type": "NUMERIC",
        "Value": 8,
    }
    assert rows["TicketNumber"]["Value"] == "0001" and rows["OwnerID"]["Value"] == 1
    assert conditions["OR"] == [
        {"Field": "Title", "Operator": "CONTAINS", "Value": "Synthetic"},
        {"Field": "TicketNumber", "Operator": "CONTAINS", "Value": "Synthetic"},
    ]
    assert "include" not in requests[1].url.params


@pytest.mark.parametrize(
    "args", [{"contact_id": True}, {"organisation_id": "8"}, {"contact_id": 0}]
)
async def test_invalid_mcp_ids_rejected_before_configuration(args):
    async with Client(create_server()) as c:
        assert (await c.call_tool("kix_search_tickets", args, raise_on_error=False)).is_error


def test_existing_search_contract_is_unchanged_without_customer_ids():
    assert TicketSearch(ticket_number="0001").to_search() == {
        "Ticket": {"AND": [{"Field": "TicketNumber", "Operator": "EQ", "Value": "0001"}]}
    }


@pytest.mark.parametrize(
    "args,count",
    [
        ({"contact_id": 7}, 1),
        ({"contact_id": 9}, 0),
        ({"organisation_id": 8}, 1),
        ({"organisation_id": 9}, 0),
        ({"contact_id": 7, "organisation_id": 9}, 0),
    ],
)
async def test_positive_and_negative_customer_search_backend_contract(monkeypatch, args, count):
    from test_targeted_research import TICKET

    from kix_mcp_server.api.client import KixClient

    requests = []

    def handler(r):
        requests.append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        assert r.url.path.endswith("/tickets")
        rows = json.loads(r.url.params["search"])["Ticket"]["AND"]
        matching = all(
            c["Value"] == {"ContactID": 7, "OrganisationID": 8}[c["Field"]] for c in rows
        )
        return httpx.Response(200, json={"Ticket": [TICKET] if matching else []})

    monkeypatch.setattr(
        "kix_mcp_server.tools.tickets.KixClient",
        lambda s: KixClient(s, transport=httpx.MockTransport(handler)),
    )
    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_search_tickets", args)).structured_content
    assert p["count"] == count
    assert all(r.url.path.endswith(("/auth", "/tickets", "/session")) for r in requests)
