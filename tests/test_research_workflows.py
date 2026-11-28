"""Cross-domain MCP acceptance with synthetic relationships, never a KIX emulator."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.assets import AssetClient
from kix_mcp_server.api.client import KixClient
from kix_mcp_server.api.contacts import ContactClient
from kix_mcp_server.api.faq import FAQClient
from kix_mcp_server.api.faq_categories import FAQCategoryClient
from kix_mcp_server.api.links import LinkClient
from kix_mcp_server.api.organisations import OrganisationClient
from kix_mcp_server.server import create_server


@pytest.fixture
def research_backend(monkeypatch):
    tickets = [
        dict(
            TicketID=i,
            TicketNumber=f"SYN-{i}",
            Title="Synthetic incident",
            QueueID=1,
            StateID=2,
            PriorityID=3,
            ContactID=7,
            OrganisationID=11 if i < 103 else 22,
        )
        for i in (101, 102, 103)
    ]
    organisations = {
        i: dict(ID=i, Name=f"Synthetic {i}", Number=f"00{i}", Comment="PRIVATE")
        for i in (11, 22, 33)
    }
    asset = dict(
        ConfigItemID=301, Number="000301", Name="Synthetic computer", ClassID=4, Data="PRIVATE"
    )
    contact = dict(
        ID=7,
        Fullname="Synthetic contact",
        PrimaryOrganisationID=22,
        OrganisationIDs=[33, 11, 22],
        Email="PRIVATE",
        Comment="PRIVATE",
    )
    links = [
        dict(
            ID=i,
            SourceObject="Ticket",
            SourceKey="101",
            TargetObject="ConfigItem",
            TargetKey="301",
            Type="Normal",
        )
        for i in (1, 2)
    ]
    faq = dict(
        ID=41,
        Number="00041",
        Title="Synthetic knowledge",
        CategoryID=2,
        ContentType="text/html",
        Field1="<p>Symptom</p>",
        Field2='<script>PRIVATE</script><p>Problem</p><img src="https://outside.invalid/x">',
        Field3="<p>Solution</p>",
        Field4="PRIVATE",
    )
    state = dict(requests=[], status={}, wrong_org=False)

    def page(r, rows):
        offset, limit = int(r.url.params["offset"]), int(r.url.params["limit"])
        return rows[offset : offset + limit]

    def handler(r):
        state["requests"].append(r)
        route = r.url.path.removeprefix("/api/v1/")
        if route == "auth":
            assert r.method == "POST"
            return httpx.Response(201, json={"Token": "synthetic"})
        if route == "session":
            assert r.method == "DELETE"
            return httpx.Response(204)
        assert r.method == "GET", "No business writes in research workflows"
        assert not r.url.params.get("include") and not r.url.params.get("expand")
        assert r.url.host == "example.invalid"
        if route in state["status"]:
            return httpx.Response(state["status"][route], json={})
        if route == "tickets":
            conditions = json.loads(r.url.params["search"])["Ticket"]["AND"]
            assert conditions == [
                dict(Field="ContactID", Operator="EQ", Type="NUMERIC", Value=7),
                dict(Field="OrganisationID", Operator="EQ", Type="NUMERIC", Value=11),
            ]
            data = dict(Ticket=page(r, tickets[:2]))
        elif route.startswith("tickets/"):
            data = dict(
                Ticket=next(t for t in tickets if t["TicketID"] == int(route.split("/")[1]))
            )
        elif route == "contacts/7":
            data = dict(Contact=contact)
        elif route.startswith("organisations/"):
            row = organisations[int(route.split("/")[1])]
            data = dict(Organisation=row | (dict(ID=99) if state["wrong_org"] else {}))
        elif route == "links":
            conditions = json.loads(r.url.params["search"])["Link"]["AND"]
            assert conditions[0]["Value"] in ("Ticket", "ConfigItem")
            assert conditions[1]["Value"] in ("101", "301")
            data = dict(Link=page(r, links))
        elif route == "cmdb/configitems/301":
            data = dict(ConfigItem=asset)
        elif route == "system/faq/categories":
            data = dict(FAQCategory=[dict(ID=2, Name="Synthetic knowledge", ParentID=0)])
        elif route == "faq/articles":
            assert json.loads(r.url.params["search"]) == dict(
                FAQArticle=dict(
                    AND=[dict(Field="CategoryID", Operator="EQ", Type="NUMERIC", Value=2)]
                )
            )
            data = dict(FAQArticle=page(r, [faq]))
        elif route == "faq/articles/41":
            data = dict(FAQArticle=faq)
        else:
            pytest.fail(f"Unexpected synthetic route {route}")
        return httpx.Response(200, json=data)

    for module, cls in (
        ("tickets", KixClient),
        ("contacts", ContactClient),
        ("organisations", OrganisationClient),
        ("links", LinkClient),
        ("assets", AssetClient),
        ("faq", FAQClient),
        ("faq_categories", FAQCategoryClient),
    ):
        monkeypatch.setattr(
            f"kix_mcp_server.tools.{module}.{cls.__name__}",
            lambda settings, cls=cls: cls(settings, transport=httpx.MockTransport(handler)),
        )
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    return state


async def invoke(client, name, **kwargs):
    return (await client.call_tool(name, kwargs)).structured_content


async def test_ticket_customer_asset_workflow_preserves_distinct_relationships(research_backend):
    state = research_backend
    results = []
    async with Client(create_server()) as c:
        # A full final page alone is not proof that there is no next page.
        for offset in (0, 1, 2):
            results.append(
                await invoke(
                    c,
                    "kix_search_tickets",
                    contact_id=7,
                    organisation_id=11,
                    limit=1,
                    offset=offset,
                )
            )
        assert [p["count"] for p in results] == [1, 1, 0]
        assert [t["ticket_id"] for p in results for t in p["tickets"]] == [101, 102]
        context = await invoke(c, "kix_get_ticket_contact", ticket_id=101)
        assert context["organisation"]["organisation_id"] == 11
        assert context["contact"]["primary_organisation_id"] == 22
        assert context["contact_status"] == context["organisation_status"] == "resolved"
        memberships = [
            await invoke(c, "kix_get_contact_organisations", contact_id=7, limit=1, offset=i)
            for i in (0, 1)
        ]
        assert [p["has_more"] for p in memberships] == [True, False]
        assert [p["other_organisations"][0]["organisation_id"] for p in memberships] == [11, 33]
        assert all(p["primary_organisation"]["organisation_id"] == 22 for p in memberships)
        related = await invoke(c, "kix_list_ticket_asset_links", ticket_id=101, limit=2)
        assert related["count"] == 2  # two records, not two unique assets
        assert {row["peer_id"] for row in related["links"]} == {301}
        reverse = await invoke(c, "kix_list_asset_ticket_links", asset_id=301, limit=2)
        assert all(
            row["peer_id"] == 101 and row["status"] == "resolved" for row in reverse["links"]
        )
        details = await invoke(c, "kix_get_asset", asset_id=301)
        assert details["asset_number"] == "000301"
    assert "PRIVATE" not in json.dumps([results, context, memberships, related, reverse, details])
    # Within a link page duplicate peer IDs cause one peer read, not recursive expansion.
    assert len([r for r in state["requests"] if r.url.path.endswith("/cmdb/configitems/301")]) == 3
    assert (
        len([r for r in state["requests"] if r.method == "POST"])
        == len([r for r in state["requests"] if r.method == "DELETE"])
        == 9
    )


@pytest.mark.parametrize("status", [403, 404])
async def test_research_retains_unavailable_relationship_without_inferred_substitute(
    research_backend, status
):
    state = research_backend
    state["status"] = {"organisations/11": status, "cmdb/configitems/301": status}
    async with Client(create_server()) as c:
        context = await invoke(c, "kix_get_ticket_contact", ticket_id=101)
        assert context["organisation_status"] == "unavailable" and context["organisation"] is None
        assert (
            context["organisation_id"] == 11 and context["contact"]["primary_organisation_id"] == 22
        )
        related = await invoke(c, "kix_list_ticket_asset_links", ticket_id=101)
        assert related["count"] == 2
        assert all(
            row["status"] == "unavailable" and row["peer"] is None for row in related["links"]
        )


@pytest.mark.parametrize("status", [401, 500])
async def test_research_does_not_turn_auth_or_server_failure_into_empty_context(
    research_backend, status
):
    research_backend["status"] = {"organisations/11": status, "cmdb/configitems/301": status}
    async with Client(create_server()) as c:
        for tool, args in (
            ("kix_get_ticket_contact", dict(ticket_id=101)),
            ("kix_list_ticket_asset_links", dict(ticket_id=101)),
        ):
            result = await c.call_tool(tool, args, raise_on_error=False)
            assert result.is_error


async def test_cross_domain_identity_mismatch_aborts(research_backend):
    research_backend["wrong_org"] = True
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_get_ticket_contact", dict(ticket_id=101), raise_on_error=False
        )
        assert result.is_error


async def test_category_to_faq_content_workflow_is_mock_only_and_gated(
    research_backend, monkeypatch
):
    async with Client(create_server()) as c:
        categories = await invoke(c, "kix_list_faq_categories")
        category_id = categories["categories"][0]["category_id"]
        denied = await c.call_tool(
            "kix_search_faq_articles", dict(category_id=category_id), raise_on_error=False
        )
        assert denied.is_error and "disabled locally" in denied.content[0].text
        assert not any("/faq/articles" in r.url.path for r in research_backend["requests"])
        monkeypatch.setenv("KIX_FAQ_ENABLED", "true")  # isolated MockTransport only
        articles = await invoke(c, "kix_search_faq_articles", category_id=category_id, limit=1)
        detail = await invoke(
            c,
            "kix_get_faq_article",
            article_id=articles["articles"][0]["article_id"],
            max_body_chars=4,
        )
        assert [s["text"] for s in detail["sections"]] == ["Symp", "Prob", "Solu"]
        assert all(s["truncated"] for s in detail["sections"])
        assert "PRIVATE" not in json.dumps(detail) and "https://" not in json.dumps(detail)
        tail = await invoke(
            c, "kix_search_faq_articles", category_id=category_id, limit=1, offset=1
        )
        assert tail["count"] == 0
