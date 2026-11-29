"""Synthetic customer research: scoped config, equal IDs and explicit party relationships."""

import json

import httpx
import pytest
from fastmcp import Client
from test_contexts import profile

from kix_mcp_server.api.contacts import ContactClient
from kix_mcp_server.api.organisations import OrganisationClient
from kix_mcp_server.asset_config import AssetPolicy
from kix_mcp_server.server import create_server


@pytest.fixture(params=["customer-a", "customer-b"])
def customer(request, tmp_path, monkeypatch):
    label = request.param
    email = label == "customer-b"
    field = "General.Model" if not email else "Software.OperatingSystem"
    directory = profile(
        tmp_path,
        label,
        text=(
            f"KIX_BASE_URL=https://shared.example.invalid/api/v1\nKIX_USERNAME={label}\n"
            f"KIX_PASSWORD=synthetic-{label}\nKIX_CONTACT_EMAIL_ENABLED={str(email).lower()}\n"
            "KIX_ASSET_FIELDS='" + json.dumps({"4": [field]}) + "'\n"
        ),
    )
    other = profile(tmp_path, "foreign")
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    for name, value in dict(
        BASE_URL="https://wrong.example.invalid/api/v1",
        USERNAME="wrong",
        PASSWORD="wrong",
        CONTACT_EMAIL_ENABLED="true",
        ASSET_FIELDS='{"4":["General.Secret"]}',
    ).items():
        monkeypatch.setenv("KIX_" + name, value)
    (tmp_path / ".env").write_text("KIX_USERNAME=wrong\nKIX_PASSWORD=wrong\n")
    state = dict(
        requests=[], denied=403, contact_id=1, label=label, email=email, field=field, other=other
    )

    def handler(r):
        state["requests"].append(r)
        assert r.url.host == "shared.example.invalid"
        if r.url.path.endswith("/auth"):
            assert json.loads(r.content) == dict(
                UserLogin=label, Password="synthetic-" + label, UserType="Agent"
            )
            return httpx.Response(201, json={"Token": "token-" + label})
        assert r.headers["Authorization"] == "Token token-" + label
        if r.method == "DELETE":
            return httpx.Response(204)
        assert r.method == "GET"
        contact = dict(
            ID=state["contact_id"],
            Fullname="Contact " + label,
            PrimaryOrganisationID=2,
            OrganisationIDs=[2, 3],
            Email=label + "@example.invalid",
        )
        if r.url.path.endswith("/tickets/1"):
            return httpx.Response(
                200, json={"Ticket": dict(TicketID=1, ContactID="1", OrganisationID="1")}
            )
        if r.url.path.endswith("/contacts/1"):
            return httpx.Response(200, json={"Contact": contact})
        if r.url.path.endswith("/contacts"):
            search = json.loads(r.url.params["search"])
            org = search["Contact"]["AND"][0]["Value"]
            return httpx.Response(200, json={"Contact": [contact] if org == 2 else []})
        if r.url.path.endswith("/organisations/3"):
            return httpx.Response(state["denied"], json={"message": "PRIVATE"})
        for org_id, name in ((1, "Ticket Org "), (2, "Primary Org ")):
            if r.url.path.endswith(f"/organisations/{org_id}"):
                return httpx.Response(
                    200,
                    json={
                        "Organisation": dict(ID=org_id, Name=name + label, Number=f"000{org_id}")
                    },
                )
        pytest.fail("Unexpected route")

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        "kix_mcp_server.tools.contacts.ContactClient",
        lambda s: ContactClient(s, transport=transport),
    )
    monkeypatch.setattr(
        "kix_mcp_server.tools.organisations.OrganisationClient",
        lambda s: OrganisationClient(s, transport=transport),
    )
    return state


async def test_customer_party_workflow_does_not_conflate_organisations(customer, monkeypatch):
    async with Client(create_server(modules=("contacts", "organisations"))) as client:
        info = (await client.call_tool("server_info", {})).structured_content
        assert info["context"]["context_id"] == customer["label"]
        # Changing a process variable cannot retarget an already-bound context.
        monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(customer["other"]))
        party = await client.call_tool(
            "kix_get_ticket_contact", dict(ticket_id=1, include_email=customer["email"])
        )
        assert not party.is_error
        data = party.structured_content
        assert (
            data["organisation_id"] == 1
            and data["organisation"]["name"] == "Ticket Org " + customer["label"]
        )
        assert data["contact"]["primary_organisation_id"] == 2
        assert data["contact"]["fullname"] == "Contact " + customer["label"]
        assert data["contact"]["email_included"] == customer["email"]
        assert data["contact"]["email"] == (
            customer["label"] + "@example.invalid" if customer["email"] else None
        )
        membership = (
            await client.call_tool("kix_get_contact_organisations", dict(contact_id=1))
        ).structured_content
        assert (
            membership["primary_organisation_id"] == 2
            and membership["primary_status"] == "resolved"
        )
        assert membership["other_organisations"] == [
            dict(organisation_id=3, status="unavailable", organisation=None)
        ]
        assert "email" not in json.dumps(membership)
        assert AssetPolicy().paths(4) == (customer["field"],)
        # Ticket organisation is not automatically a contact membership.
        empty = (
            await client.call_tool("kix_search_contacts", dict(organisation_id=1))
        ).structured_content
        found = (
            await client.call_tool("kix_search_contacts", dict(organisation_id=2))
        ).structured_content
        assert empty["count"] == 0 and found["count"] == 1
    assert all(
        r.method == "GET" or r.url.path.endswith(("/auth", "/session"))
        for r in customer["requests"]
    )


async def test_customer_session_loss_is_not_partial_membership_success(customer):
    customer["denied"] = 401
    async with Client(create_server(modules=("organisations",))) as client:
        result = await client.call_tool(
            "kix_get_contact_organisations", dict(contact_id=1), raise_on_error=False
        )
        assert result.is_error and "PRIVATE" not in result.content[0].text


async def test_customer_object_binding_is_still_strict(customer):
    customer["contact_id"] = 2
    async with Client(create_server(modules=("contacts",))) as client:
        result = await client.call_tool("kix_get_contact", dict(contact_id=1), raise_on_error=False)
        assert result.is_error


async def test_customer_email_optin_is_file_scoped_before_auth(customer):
    async with Client(create_server(modules=("contacts",))) as client:
        result = await client.call_tool(
            "kix_get_contact", dict(contact_id=1, include_email=True), raise_on_error=False
        )
        if customer["email"]:
            assert not result.is_error and result.structured_content["email_included"]
        else:
            assert result.is_error and not customer["requests"]
