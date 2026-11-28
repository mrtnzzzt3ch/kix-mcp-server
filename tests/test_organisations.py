"""Synthetic organisation research and bounded contact membership resolution."""

import json

import httpx
import pytest
from fastmcp import Client
from pydantic import ValidationError

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

ORG = dict(
    ID=8,
    Name="Synthetic Org",
    Number="0008",
    Street="PRIVATE",
    Comment="PRIVATE",
    Contacts=[{"Email": "PRIVATE"}],
    ParentID=99,
)


@pytest.fixture
def org_api(monkeypatch):
    from kix_mcp_server.api.organisations import OrganisationClient

    state = dict(
        requests=[],
        orgs=[ORG.copy()],
        contact=dict(
            ID=7,
            PrimaryOrganisationID=8,
            OrganisationIDs=[8, 9, 10],
            Fullname="PRIVATE",
            Email="PRIVATE",
        ),
        body={},
        status={},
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
            {"Organisation": state["orgs"]}
            if route == "organisations"
            else {"Contact": state["contact"]}
            if route == "contacts/7"
            else {"Organisation": {**ORG, "ID": int(route.split("/")[-1])}}
        )
        return httpx.Response(200, json=data)

    settings = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=settings):
        return OrganisationClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.organisations.OrganisationClient", factory)
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    return state, factory


async def test_discover_and_call_minimal_tools(org_api):
    state, _ = org_api
    async with Client(create_server()) as c:
        assert {
            "kix_list_organisations",
            "kix_search_organisations",
            "kix_get_organisation",
            "kix_get_contact_organisations",
        } <= {t.name for t in await c.list_tools()}
        for name, args in [
            ("kix_list_organisations", {}),
            ("kix_search_organisations", {"query": "Org"}),
            ("kix_get_organisation", {"organisation_id": 8}),
            ("kix_get_contact_organisations", {"contact_id": 7}),
        ]:
            p = (await c.call_tool(name, args)).structured_content
            assert "PRIVATE" not in json.dumps(p)
    gets = [r for r in state["requests"] if r.method == "GET"]
    for r in gets:
        assert not r.url.params.get("include")
        assert r.url.params["fields"] in (
            "Organisation.ID,Organisation.Name,Organisation.Number",
            "Contact.ID,Contact.PrimaryOrganisationID,Contact.OrganisationIDs",
        )
    assert all(
        r.method in ("GET", "DELETE") or r.url.path.endswith("/auth") for r in state["requests"]
    )


async def test_search_string_number_and_combined_name(org_api):
    from kix_mcp_server.models.organisations import OrganisationSearch

    state, factory = org_api
    async with factory() as c:
        p = await c.search_organisations(
            OrganisationSearch(query='  Org"  ', number="  0008  ", limit=5, offset=10)
        )
    assert p.organisations[0].number == "0008" and p.count == 1 and p.limit == 5 and p.offset == 10
    r = next(r for r in state["requests"] if r.method == "GET")
    assert r.url.params["sort"] == "Organisation.ID:numeric" and r.url.params["offset"] == "10"
    assert json.loads(r.url.params["search"]) == {
        "Organisation": {
            "AND": [
                {"Field": "Name", "Operator": "CONTAINS", "Value": 'Org"'},
                {"Field": "Number", "Operator": "EQ", "Value": "0008"},
            ]
        }
    }


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"query": ""},
        {"query": "x\n\x00"},
        {"number": "\n"},
        {"query": "x" * 201},
        {"number": 1},
        {"number": "x" * 257},
        {"query": True},
        {"query": "a", "limit": True},
        {"query": "a", "offset": -1},
        {"query": "a", "raw": {}},
    ],
)
def test_invalid_search(args):
    from kix_mcp_server.models.organisations import OrganisationSearch

    with pytest.raises(ValidationError):
        OrganisationSearch(**args)


@pytest.mark.parametrize("args", [{"query": "Org"}, {"number": "0008"}])
async def test_single_search_conditions(org_api, args):
    from kix_mcp_server.models.organisations import OrganisationSearch

    _, factory = org_api
    async with factory() as c:
        assert (await c.search_organisations(OrganisationSearch(**args))).count == 1


async def test_memberships_are_separate_deduplicated_and_paged(org_api):
    state, factory = org_api
    state["contact"]["OrganisationIDs"] = [10, 8, 9, 9]
    async with factory() as c:
        p = await c.get_contact_organisations(7, limit=1, offset=1)
    assert p.primary_organisation.organisation_id == 8 and p.primary_status == "resolved"
    assert p.memberships_status == "listed" and p.membership_ids == [10, 8, 9, 9]
    assert [o.organisation_id for o in p.other_organisations] == [10]
    assert p.count == 1 and p.limit == 1 and p.offset == 1 and not p.has_more
    assert [r.url.path for r in state["requests"] if r.method == "GET"] == [
        "/api/v1/contacts/7",
        "/api/v1/organisations/8",
        "/api/v1/organisations/10",
    ]


@pytest.mark.parametrize(
    "contact,primary,memberships,has_more",
    [
        ({"ID": 7}, "unknown", "unknown", None),
        (
            {"ID": 7, "PrimaryOrganisationID": None, "OrganisationIDs": None},
            "not_assigned",
            "unknown",
            None,
        ),
        (
            {"ID": 7, "PrimaryOrganisationID": 0, "OrganisationIDs": []},
            "not_assigned",
            "listed",
            False,
        ),
        ({"ID": 7, "PrimaryOrganisationID": 8}, "resolved", "unknown", None),
        ({"ID": 7, "OrganisationIDs": [8]}, "unknown", "listed", False),
    ],
)
async def test_unknown_and_empty_memberships(org_api, contact, primary, memberships, has_more):
    state, factory = org_api
    state["contact"] = contact
    async with factory() as c:
        p = await c.get_contact_organisations(7)
    assert p.primary_status == primary and p.memberships_status == memberships
    assert p.has_more == has_more
    if primary != "resolved":
        assert p.primary_organisation is None


async def test_membership_fanout_bound_and_empty_offset(org_api):
    state, factory = org_api
    state["contact"] = {"ID": 7, "PrimaryOrganisationID": 1, "OrganisationIDs": list(range(1, 101))}
    async with factory() as c:
        p = await c.get_contact_organisations(7, limit=20)
        assert p.count == 20 and p.has_more
        assert len([r for r in state["requests"] if r.method == "GET"]) == 22
        p = await c.get_contact_organisations(7, offset=999)
        assert not p.other_organisations and not p.has_more


@pytest.mark.parametrize("status", [403, 404])
async def test_unavailable_memberships_remain_identified(org_api, status):
    state, factory = org_api
    state["status"] = {"organisations/8": status, "organisations/9": status}
    async with factory() as c:
        p = await c.get_contact_organisations(7)
    assert p.primary_status == "unavailable" and p.primary_organisation_id == 8
    assert (
        p.other_organisations[0].organisation_id == 9
        and p.other_organisations[0].status == "unavailable"
    )
    assert p.other_organisations[0].organisation is None
    assert p.other_organisations[1].status == "resolved"


@pytest.mark.parametrize(
    "route", ["organisations", "organisations/8", "contacts/7", "organisations/9"]
)
@pytest.mark.parametrize("status", [401, 500])
async def test_http_failure_not_partial_success(org_api, route, status):
    state, _ = org_api
    state["status"][route] = status
    tool = (
        "kix_list_organisations"
        if route == "organisations"
        else "kix_get_organisation"
        if route == "organisations/8"
        else "kix_get_contact_organisations"
    )
    args = (
        {}
        if route == "organisations"
        else {"organisation_id": 8}
        if route == "organisations/8"
        else {"contact_id": 7}
    )
    async with Client(create_server()) as c:
        r = await c.call_tool(tool, args, raise_on_error=False)
        assert r.is_error and "PRIVATE" not in str(r)


@pytest.mark.parametrize(
    "route,body",
    [
        ("organisations", {}),
        ("organisations", {"Organisation": ORG}),
        ("organisations", {"Organisation": [ORG, ORG]}),
        ("organisations", {"Organisation": [{**ORG, "ID": 9}, ORG]}),
        ("organisations", {"Organisation": [{**ORG, "ID": True}]}),
        ("organisations/8", {"Organisation": {**ORG, "ID": 9}}),
        ("contacts/7", {"Contact": {"ID": 8}}),
        ("contacts/7", {"Contact": []}),
        ("contacts/7", {"Contact": {"ID": 7, "PrimaryOrganisationID": True}}),
        ("contacts/7", {"Contact": {"ID": 7, "OrganisationIDs": [0]}}),
        ("contacts/7", {"Contact": {"ID": 7, "OrganisationIDs": list(range(1, 102))}}),
    ],
)
async def test_invalid_bound_responses(org_api, route, body):
    from kix_mcp_server.api.errors import KixError

    state, factory = org_api
    state["body"][route] = body
    async with factory() as c:
        with pytest.raises(KixError):
            if route == "organisations":
                await c.list_organisations()
            elif route == "organisations/8":
                await c.get_organisation(8)
            else:
                await c.get_contact_organisations(7)


async def test_paging_boundaries(org_api):
    from kix_mcp_server.api.errors import KixError

    state, factory = org_api
    async with factory() as c:
        state["orgs"] = []
        assert (await c.list_organisations()).count == 0
        state["orgs"] = [{**ORG, "ID": i + 1} for i in range(3)]
        with pytest.raises(KixError):
            await c.list_organisations(limit=2)
        for value in (True, 0, "8"):
            with pytest.raises(KixError):
                await c.get_organisation(value)
            with pytest.raises(KixError):
                await c.get_contact_organisations(value)
        for args in ({"limit": 101}, {"limit": True}, {"offset": -1}):
            with pytest.raises(KixError):
                await c.list_organisations(**args)
        for args in ({"limit": 21}, {"limit": True}, {"offset": -1}):
            with pytest.raises(KixError):
                await c.get_contact_organisations(7, **args)


@pytest.mark.parametrize(
    "tool,args",
    [
        ("kix_search_organisations", {}),
        ("kix_list_organisations", {"limit": 101}),
        ("kix_get_organisation", {"organisation_id": True}),
        ("kix_get_contact_organisations", {"contact_id": 7, "limit": 21}),
        ("kix_get_contact_organisations", {"contact_id": "7"}),
    ],
)
async def test_mcp_validation_before_network(org_api, tool, args):
    state, _ = org_api
    async with Client(create_server()) as c:
        assert (await c.call_tool(tool, args, raise_on_error=False)).is_error
    assert not state["requests"]


async def test_missing_configuration_is_redacted():
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_organisations", {}, raise_on_error=False)
        assert r.is_error and "configuration" in r.content[0].text
