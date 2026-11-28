"""Synthetic contact reads, privacy boundaries and explicit ticket relationships."""

import json

import httpx
import pytest
from fastmcp import Client
from pydantic import ValidationError

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

CONTACT = dict(
    ID=7,
    Fullname="Synthetic Reader",
    PrimaryOrganisationID=8,
    OrganisationIDs=[8, 9],
    ValidID=1,
    Email="reader@example.invalid",
    Phone="PRIVATE",
    AssignedUserID=99,
    Login="PRIVATE",
    Comment="PRIVATE",
)
ORG = dict(ID=9, Name="Synthetic Org", Number="0009", Street="PRIVATE", ValidID=1)


@pytest.fixture
def contact_api(monkeypatch):
    from kix_mcp_server.api.contacts import ContactClient

    state = dict(
        requests=[],
        contact=CONTACT.copy(),
        contacts=[CONTACT.copy()],
        org=ORG.copy(),
        ticket=dict(TicketID=1, ContactID="7", OrganisationID="9"),
        status={},
        body={},
    )

    def handler(r):
        state["requests"].append(r)
        route = r.url.path.removeprefix("/api/v1/")
        if route == "auth":
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        if route in state["status"]:
            return httpx.Response(state["status"][route], json={})
        if route in state["body"]:
            return httpx.Response(200, json=state["body"][route])
        data = (
            {"Contact": state["contacts"]}
            if route == "contacts"
            else {"Contact": state["contact"]}
            if route.startswith("contacts/")
            else {"Organisation": state["org"]}
            if route.startswith("organisations/")
            else {"Ticket": state["ticket"]}
        )
        return httpx.Response(200, json=data)

    settings = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=settings):
        return ContactClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.contacts.ContactClient", factory)
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    return state, factory


async def test_tools_and_privacy_defaults(contact_api):
    state, _ = contact_api
    async with Client(create_server()) as c:
        names = {t.name for t in await c.list_tools()}
        assert {
            "kix_list_contacts",
            "kix_search_contacts",
            "kix_get_contact",
            "kix_get_ticket_contact",
        } <= names
        for name, args in [
            ("kix_list_contacts", {}),
            ("kix_search_contacts", {"query": "Reader"}),
            ("kix_get_contact", {"contact_id": 7}),
        ]:
            result = (await c.call_tool(name, args)).structured_content
            assert "PRIVATE" not in json.dumps(result)
            assert "reader@example.invalid" not in json.dumps(result)
    gets = [r for r in state["requests"] if r.method == "GET"]
    assert all("Contact.Email" not in r.url.params["fields"] for r in gets)
    assert all(not r.url.params.get("include") for r in gets)
    assert all(
        r.method in ("GET", "DELETE") or r.url.path.endswith("/auth") for r in state["requests"]
    )


async def test_page_filter_and_exact_email_optin(contact_api, monkeypatch):
    state, factory = contact_api
    monkeypatch.setenv("KIX_CONTACT_EMAIL_ENABLED", "true")
    from kix_mcp_server.models.contacts import ContactSearch

    async with factory() as c:
        p = await c.search_contacts(
            ContactSearch(query='  Read"er  ', organisation_id=9, limit=5, offset=10),
            include_email=True,
        )
    assert p.count == 1 and p.limit == 5 and p.offset == 10
    assert p.contacts[0].email == "reader@example.invalid" and p.contacts[0].email_included
    r = next(r for r in state["requests"] if r.method == "GET")
    assert r.url.params["sort"] == "Contact.ID:numeric"
    assert r.url.params["offset"] == "10" and r.url.params["limit"] == "5"
    assert json.loads(r.url.params["search"]) == {
        "Contact": {
            "OR": [
                {"Field": "Firstname", "Operator": "CONTAINS", "Value": 'Read"er'},
                {"Field": "Lastname", "Operator": "CONTAINS", "Value": 'Read"er'},
            ],
            "AND": [{"Field": "OrganisationID", "Operator": "EQ", "Type": "NUMERIC", "Value": 9}],
        }
    }
    assert "Contact.Email" in r.url.params["fields"]


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"query": ""},
        {"query": "\n"},
        {"query": "x\x00"},
        {"query": "x" * 201},
        {"organisation_id": True},
        {"organisation_id": 0},
        {"query": "a", "limit": 101},
        {"query": "a", "offset": -1},
        {"query": "a", "raw_filter": {}},
        {"query": 42},
    ],
)
def test_invalid_search(args):
    from kix_mcp_server.models.contacts import ContactSearch

    with pytest.raises(ValidationError):
        ContactSearch(**args)


@pytest.mark.parametrize(
    "tool,args",
    [
        ("kix_search_contacts", {}),
        ("kix_get_contact", {"contact_id": True}),
        ("kix_list_contacts", {"limit": 101}),
        ("kix_list_contacts", {"offset": -1}),
        ("kix_get_ticket_contact", {"ticket_id": 0}),
        ("kix_get_contact", {"contact_id": 7, "include_email": True}),
        ("kix_list_contacts", {"include_email": True}),
        ("kix_search_contacts", {"query": "x", "include_email": True}),
        ("kix_get_ticket_contact", {"ticket_id": 1, "include_email": True}),
    ],
)
async def test_validation_and_email_gate_before_network(contact_api, tool, args):
    state, _ = contact_api
    async with Client(create_server()) as c:
        r = await c.call_tool(tool, args, raise_on_error=False)
        assert r.is_error
    assert not state["requests"]


async def test_ticket_context_does_not_substitute_primary_org(contact_api):
    state, factory = contact_api
    async with factory() as c:
        result = await c.get_ticket_contact(1)
    assert result.contact_status == result.organisation_status == "resolved"
    assert result.contact.primary_organisation_id == 8
    assert result.organisation_id == result.organisation.organisation_id == 9
    assert result.organisation.number == "0009"
    assert "PRIVATE" not in result.model_dump_json()
    assert [r.url.path for r in state["requests"] if r.method == "GET"] == [
        "/api/v1/tickets/1",
        "/api/v1/contacts/7",
        "/api/v1/organisations/9",
    ]
    async with Client(create_server()) as c:
        r = (await c.call_tool("kix_get_ticket_contact", {"ticket_id": 1})).structured_content
        assert r["contact"]["contact_id"] == 7


@pytest.mark.parametrize(
    "bindings,expected",
    [
        ({}, "unknown"),
        ({"ContactID": None, "OrganisationID": None}, "not_assigned"),
        ({"ContactID": 0, "OrganisationID": "0"}, "not_assigned"),
    ],
)
async def test_missing_and_unassigned_context(contact_api, bindings, expected):
    state, factory = contact_api
    state["ticket"] = {"TicketID": 1, **bindings}
    async with factory() as c:
        r = await c.get_ticket_contact(1)
    assert r.contact_status == r.organisation_status == expected
    assert r.contact is r.organisation is None
    assert len([r for r in state["requests"] if r.method == "GET"]) == 1


@pytest.mark.parametrize("status", [403, 404])
async def test_unavailable_related_objects_keep_ticket_bindings(contact_api, status):
    state, factory = contact_api
    state["status"] = {"contacts/7": status, "organisations/9": status}
    async with factory() as c:
        r = await c.get_ticket_contact(1)
    assert r.contact_status == r.organisation_status == "unavailable"
    assert r.contact_id == 7 and r.organisation_id == 9
    assert r.contact is r.organisation is None


@pytest.mark.parametrize(
    "route,body",
    [
        ("contacts", {}),
        ("contacts", {"Contact": CONTACT}),
        ("contacts", {"Contact": [CONTACT, CONTACT]}),
        ("contacts", {"Contact": [{**CONTACT, "ID": 8}, CONTACT]}),
        ("contacts/7", {"Contact": {**CONTACT, "ID": 8}}),
        ("contacts/7", {"Contact": []}),
        ("contacts/7", {"Contact": {**CONTACT, "ID": True}}),
        ("contacts/7", {"Contact": {**CONTACT, "Fullname": 42}}),
        ("contacts/7", {"Contact": {**CONTACT, "OrganisationIDs": [True]}}),
        ("organisations/9", {"Organisation": {**ORG, "ID": 8}}),
        ("organisations/9", {"Organisation": []}),
        ("tickets/1", {"Ticket": {"TicketID": 2}}),
        ("tickets/1", {"Ticket": []}),
        *[
            ("tickets/1", {"Ticket": {"TicketID": 1, "ContactID": v}})
            for v in ("07", "-1", "1/other", True, 1.2)
        ],
    ],
)
async def test_malformed_or_misbound_results(contact_api, route, body):
    from kix_mcp_server.api.errors import KixError

    state, factory = contact_api
    state["body"][route] = body
    async with factory() as c:
        with pytest.raises(KixError):
            if route == "contacts":
                await c.list_contacts()
            elif route.startswith("contacts/"):
                await c.get_contact(7)
            else:
                await c.get_ticket_contact(1)


async def test_page_size_and_empty_results(contact_api):
    from kix_mcp_server.api.errors import KixError

    state, factory = contact_api
    async with factory() as c:
        state["contacts"] = []
        assert (await c.list_contacts()).count == 0
        state["contacts"] = [{**CONTACT, "ID": i + 1} for i in range(3)]
        with pytest.raises(KixError):
            await c.list_contacts(limit=2)
        state["contacts"] = [{**CONTACT, "ID": i + 1} for i in range(101)]
        with pytest.raises(KixError):
            await c.list_contacts()


@pytest.mark.parametrize("route", ["contacts", "contacts/7", "tickets/1", "organisations/9"])
async def test_http_failures_are_redacted(contact_api, route):
    state, _ = contact_api
    state["status"][route] = 500
    tool = (
        "kix_list_contacts"
        if route == "contacts"
        else "kix_get_contact"
        if route == "contacts/7"
        else "kix_get_ticket_contact"
    )
    args = (
        {}
        if route == "contacts"
        else {"contact_id": 7}
        if route == "contacts/7"
        else {"ticket_id": 1}
    )
    async with Client(create_server()) as c:
        r = await c.call_tool(tool, args, raise_on_error=False)
        assert r.is_error and "500" in r.content[0].text
        assert "PRIVATE" not in str(r)


async def test_low_level_input_boundaries(contact_api):
    from kix_mcp_server.api.errors import KixError

    _, factory = contact_api
    async with factory() as c:
        for value in (True, 0, "7"):
            with pytest.raises(KixError):
                await c.get_contact(value)
            with pytest.raises(KixError):
                await c.get_ticket_contact(value)
        for args in ({"limit": True}, {"offset": -1}, {"include_email": "yes"}):
            with pytest.raises(KixError):
                await c.list_contacts(**args)


async def test_organisation_only_filter(contact_api):
    from kix_mcp_server.models.contacts import ContactSearch

    state, factory = contact_api
    async with factory() as c:
        await c.search_contacts(ContactSearch(organisation_id=8))
    r = next(r for r in state["requests"] if r.method == "GET")
    assert json.loads(r.url.params["search"]) == {
        "Contact": {
            "AND": [{"Field": "OrganisationID", "Operator": "EQ", "Type": "NUMERIC", "Value": 8}]
        }
    }


async def test_missing_names_are_not_synthesized_and_unsolicited_email_is_discarded(contact_api):
    state, factory = contact_api
    state["contact"] = {
        "ID": 7,
        "Firstname": "PRIVATE",
        "Lastname": "PRIVATE",
        "Email": 42,
        "email_included": True,
        "PrimaryOrganisationID": None,
    }
    async with factory() as c:
        result = await c.get_contact(7)
    assert result.fullname is None and result.email is None and not result.email_included
    assert result.organisation_ids is None and result.primary_organisation_id is None


async def test_context_email_requires_two_optins(contact_api, monkeypatch):
    state, _ = contact_api
    monkeypatch.setenv("KIX_CONTACT_EMAIL_ENABLED", "true")
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_get_contact", {"contact_id": 7})).structured_content
        assert p["email"] is None
        p = (
            await c.call_tool("kix_get_ticket_contact", {"ticket_id": 1, "include_email": True})
        ).structured_content
        assert p["contact"]["email"] == "reader@example.invalid"
        assert p["contact"]["email_included"]


async def test_no_primary_organisation_fallback(contact_api):
    state, factory = contact_api
    state["ticket"] = {"TicketID": 1, "ContactID": 7}
    async with factory() as c:
        r = await c.get_ticket_contact(1)
    assert r.contact.primary_organisation_id == 8
    assert r.organisation is None and r.organisation_status == "unknown"
    assert not any("/organisations/" in r.url.path for r in state["requests"])


async def test_missing_config_and_malformed_policy_are_redacted(monkeypatch):
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_contacts", {}, raise_on_error=False)
        assert r.is_error and "KIX configuration is missing or invalid" in r.content[0].text
        monkeypatch.setenv("KIX_CONTACT_EMAIL_ENABLED", "PRIVATE-NOT-BOOL")
        r = await c.call_tool(
            "kix_get_contact", {"contact_id": 1, "include_email": True}, raise_on_error=False
        )
        assert r.is_error and "PRIVATE-NOT-BOOL" not in str(r)


@pytest.mark.parametrize(
    "method,args",
    [
        ("kix_list_contacts", {"include_email": "true"}),
        ("kix_search_contacts", {"query": "\n"}),
        ("kix_get_contact", {"contact_id": "7"}),
        ("kix_get_ticket_contact", {"ticket_id": True}),
    ],
)
async def test_mcp_rejects_coercion_and_empty_query(contact_api, method, args):
    state, _ = contact_api
    async with Client(create_server()) as c:
        assert (await c.call_tool(method, args, raise_on_error=False)).is_error
    assert not state["requests"]


@pytest.mark.parametrize("route", ["contacts/7", "organisations/9"])
async def test_related_authentication_failure_must_not_be_partial_success(contact_api, route):
    state, _ = contact_api
    state["status"][route] = 401
    async with Client(create_server()) as c:
        result = await c.call_tool("kix_get_ticket_contact", {"ticket_id": 1}, raise_on_error=False)
        assert result.is_error
        assert "authentication failed" in result.content[0].text
