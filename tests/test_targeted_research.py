"""Synthetic contracts for exact, temporal and ownership research."""

import json

import httpx
import pytest
from fastmcp import Client
from pydantic import ValidationError

from kix_mcp_server.api.client import KixClient
from kix_mcp_server.models.search import TicketSearch
from kix_mcp_server.server import create_server

TICKET = {
    "TicketID": 1,
    "TicketNumber": "SYN-0001",
    "Title": "Synthetic",
    "QueueID": 1,
    "StateID": 2,
    "PriorityID": 3,
    "Queue": "Support",
    "State": "open",
    "Priority": "normal",
    "OwnerID": 7,
    "Owner": "owner",
    "ResponsibleID": 8,
    "Responsible": "responsible",
    "TypeID": 1,
    "Type": "Incident",
    "LockID": 1,
    "Lock": "unlock",
    "Created": "2026-11-01 10:00:00",
    "Changed": "2026-11-02 11:00:00",
}


@pytest.fixture
def api(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "KIX_BASE_URL=https://kix.example.invalid/api/v1\n"
        "KIX_USERNAME=reader\nKIX_PASSWORD=synthetic\n"
    )
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(
            200, json={"Ticket": [TICKET] if request.url.path.endswith("/tickets") else TICKET}
        )

    def factory(settings):
        return KixClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.tickets.KixClient", factory)
    return requests, factory


async def test_exact_temporal_owner_search_through_mcp(api):
    requests, _ = api
    args = dict(
        ticket_number="SYN-0001",
        owner_login="owner",
        responsible_id=8,
        created_from="2026-11-01 00:00:00",
        created_before="2026-12-01 00:00:00",
        changed_from="2026-11-02 00:00:00",
        changed_before="2026-11-03 00:00:00",
    )
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_search_tickets", args)
    assert result.structured_content["count"] == 1
    search = json.loads(requests[1].url.params["search"])["Ticket"]
    assert {
        (condition["Field"], condition["Operator"], condition["Value"])
        for condition in search["AND"]
    } == {
        ("TicketNumber", "EQ", "SYN-0001"),
        ("Owner", "EQ", "owner"),
        ("ResponsibleID", "EQ", 8),
        ("CreateTime", "GTE", "2026-11-01 00:00:00"),
        ("CreateTime", "LT", "2026-12-01 00:00:00"),
        ("LastChangeTime", "GTE", "2026-11-02 00:00:00"),
        ("LastChangeTime", "LT", "2026-11-03 00:00:00"),
    }
    assert [r.method for r in requests] == ["POST", "GET", "DELETE"]


async def test_ticket_detail_projection_through_mcp(api):
    requests, _ = api
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_get_ticket", {"ticket_id": 1})
    data = result.structured_content
    assert (data["owner_id"], data["owner_login"]) == (7, "owner")
    assert (data["responsible_id"], data["responsible_login"]) == (8, "responsible")
    assert (data["lock_id"], data["lock_name"], data["type_name"]) == (1, "unlock", "Incident")
    assert data["created_at"] == TICKET["Created"] and data["changed_at"] == TICKET["Changed"]
    fields = requests[1].url.params["fields"].split(",")
    assert all(f.startswith("Ticket.") for f in fields)
    assert "Ticket.Created" in fields and "Ticket.CreateTime" not in fields


@pytest.mark.parametrize(
    "args",
    [
        {"ticket_number": " "},
        {"ticket_number": 1},
        {"ticket_number": "x\ny"},
        {"owner_id": True},
        {"responsible_id": 0},
        {"owner_login": " "},
        {"owner_login": "x", "owner_id": 1},
        {"responsible_login": "x", "responsible_id": 1},
        {"created_from": "2026-02-30 00:00:00"},
        {"created_before": "2026-11-01"},
        {"changed_from": "2026-11-01T00:00:00Z"},
        {"changed_before": "2026-1-1 0:0:0"},
        {"created_from": "2026-12-01 00:00:00", "created_before": "2026-11-01 00:00:00"},
        {"changed_from": "2026-11-01 00:00:00", "changed_before": "2026-11-01 00:00:00"},
    ],
)
async def test_invalid_new_arguments_do_not_connect(api, args):
    requests, _ = api
    with pytest.raises(ValidationError):
        TicketSearch(**args)
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_search_tickets", args, raise_on_error=False)
    assert result.is_error and requests == []


def test_ids_and_logins_are_distinct_from_historical_editors():
    search = TicketSearch(owner_id=7, responsible_login="reader", query="printer").to_search()[
        "Ticket"
    ]
    assert {tuple(item.values()) for item in search["AND"]} == {
        ("OwnerID", "EQ", 7),
        ("Responsible", "EQ", "reader"),
    }
    assert len(search["OR"]) == 2


@pytest.mark.parametrize(
    "args",
    [
        {"ticket_number": "001"},
        {"owner_id": 1},
        {"owner_login": "reader"},
        {"responsible_id": 1},
        {"responsible_login": "reader"},
        {"created_from": "2026-01-01 00:00:00"},
        {"created_before": "2026-02-01 00:00:00"},
        {"changed_from": "2026-01-01 00:00:00"},
        {"changed_before": "2026-02-01 00:00:00"},
    ],
)
def test_each_new_condition_works_independently(args):
    assert len(TicketSearch(**args).to_search()["Ticket"]["AND"]) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"OwnerID": True},
        {"ResponsibleID": -1},
        {"TypeID": "1"},
        {"Lock": "x" * 1025},
        {"Created": 123},
        {"Changed": "x" * 129},
    ],
)
def test_invalid_additional_details_are_rejected(changes):
    from kix_mcp_server.models.tickets import TicketEnvelope

    with pytest.raises(ValidationError):
        TicketEnvelope.model_validate({"Ticket": dict(TICKET, **changes)})


def test_missing_optional_details_stay_unknown():
    from kix_mcp_server.models.tickets import TicketEnvelope

    original = {
        k: TICKET[k]
        for k in ["TicketID", "TicketNumber", "Title", "QueueID", "StateID", "PriorityID"]
    }
    detail = TicketEnvelope.model_validate({"Ticket": original}).ticket
    assert detail.owner_login is None and detail.responsible_id is None
    assert detail.lock_name is None and detail.created_at is None


def test_values_cannot_inject_raw_conditions():
    text = '001"},"Operator":"NE","Value":"other'
    search = TicketSearch(ticket_number=text, owner_login=" reader ").to_search()["Ticket"]
    assert search["AND"] == [
        {"Field": "TicketNumber", "Operator": "EQ", "Value": text},
        {"Field": "Owner", "Operator": "EQ", "Value": "reader"},
    ]
    assert json.loads(json.dumps(search)) == search


@pytest.mark.parametrize(
    "field", ["created_from", "created_before", "changed_from", "changed_before"]
)
def test_date_comparisons_declare_datetime_type(field):
    condition = TicketSearch(**{field: "2026-11-01 00:00:00"}).to_search()["Ticket"]["AND"][0]
    assert condition["Type"] == "DATETIME"
