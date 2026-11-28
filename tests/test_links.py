"""Synthetic ticket/asset links: fixed filters, direction, object checks and bounded reads."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

LINK = dict(
    ID=3,
    SourceObject="Ticket",
    SourceKey="1",
    TargetObject="ConfigItem",
    TargetKey="2",
    Type="ParentChild",
    CreateBy="PRIVATE",
)


@pytest.fixture
def link_api(monkeypatch):
    from kix_mcp_server.api.links import LinkClient

    state = dict(requests=[], links=[LINK.copy()], status={}, body={})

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
        i = int(route.rsplit("/", 1)[-1]) if "/" in route else 0
        d = (
            {"Link": state["links"]}
            if route == "links"
            else {
                "Ticket": dict(
                    TicketID=i, TicketNumber="0001", Title="Synthetic ticket", Owner="PRIVATE"
                )
            }
            if route.startswith("tickets/")
            else {
                "ConfigItem": dict(
                    ConfigItemID=i, Number="0002", Name="Synthetic asset", Data="PRIVATE"
                )
            }
        )
        return httpx.Response(200, json=d)

    reader_settings = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=reader_settings):
        return LinkClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.links.LinkClient", factory)
    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    return state, factory


async def test_discover_and_outgoing_link(link_api):
    state, _ = link_api
    async with Client(create_server()) as c:
        assert {"kix_list_ticket_asset_links", "kix_list_asset_ticket_links"} <= {
            t.name for t in await c.list_tools()
        }
        p = (
            await c.call_tool(
                "kix_list_ticket_asset_links", {"ticket_id": 1, "limit": 5, "offset": 10}
            )
        ).structured_content
    assert p["count"] == 1 and p["offset"] == 10 and p["limit"] == 5
    assert p["source"]["object_type"] == "Ticket" and p["source"]["object_id"] == 1
    entry = p["links"][0]
    assert entry["direction"] == "outgoing" and entry["link_type"] == "ParentChild"
    assert (
        entry["peer_id"] == 2
        and entry["peer"]["number"] == "0002"
        and entry["status"] == "resolved"
    )
    assert "PRIVATE" not in json.dumps(p)
    gets = [r for r in state["requests"] if r.method == "GET"]
    assert [r.url.path for r in gets] == [
        "/api/v1/tickets/1",
        "/api/v1/links",
        "/api/v1/cmdb/configitems/2",
    ]
    r = gets[1]
    assert r.url.params["sort"] == "Link.ID:numeric"
    assert json.loads(r.url.params["search"]) == {
        "Link": {
            "AND": [
                {"Field": "Object", "Operator": "EQ", "Value": "Ticket"},
                {"Field": "ObjectID", "Operator": "EQ", "Value": "1"},
            ]
        }
    }
    assert json.loads(r.url.params["filter"]) == {
        "Link": {
            "OR": [
                {"Field": "SourceObject", "Operator": "EQ", "Value": "ConfigItem"},
                {"Field": "TargetObject", "Operator": "EQ", "Value": "ConfigItem"},
            ]
        }
    }
    assert all(not r.url.params.get("include") for r in gets)
    assert all(
        r.method in ("GET", "DELETE") or r.url.path.endswith("/auth") for r in state["requests"]
    )


async def test_asset_reverse_and_ticket_incoming(link_api):
    state, factory = link_api
    async with factory() as c:
        p = await c.list_asset_ticket_links(2)
        assert p.links[0].direction == "incoming" and p.links[0].peer.object_id == 1
        state["links"] = [
            dict(
                ID=4,
                SourceObject="ConfigItem",
                SourceKey=2,
                TargetObject="Ticket",
                TargetKey=1,
                Type="Normal",
            )
        ]
        p = await c.list_ticket_asset_links(1)
        assert p.links[0].direction == "incoming"
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_list_asset_ticket_links", {"asset_id": 2})).structured_content
        assert p["links"][0]["direction"] == "outgoing"


@pytest.mark.parametrize("route", ["tickets/1", "cmdb/configitems/2", "links"])
async def test_source_and_link_permissions_do_not_become_empty_success(link_api, route):
    state, factory = link_api
    state["status"][route] = 403
    from kix_mcp_server.api.errors import KixError

    async with factory() as c:
        with pytest.raises(KixError):
            if route.startswith("cmdb"):
                await c.list_asset_ticket_links(2)
            else:
                await c.list_ticket_asset_links(1)
    if route != "links":
        assert not any(r.url.path.endswith("/links") for r in state["requests"])


@pytest.mark.parametrize("status", [403, 404])
async def test_peer_unavailable_does_not_hide_link_id(link_api, status):
    state, factory = link_api
    state["status"]["cmdb/configitems/2"] = status
    async with factory() as c:
        p = await c.list_ticket_asset_links(1)
    assert (
        p.links[0].status == "unavailable" and p.links[0].peer_id == 2 and p.links[0].peer is None
    )
    assert p.count == 1


@pytest.mark.parametrize("status", [401, 500])
async def test_peer_failure_is_not_partial_success(link_api, status):
    state, _ = link_api
    state["status"]["cmdb/configitems/2"] = status
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_ticket_asset_links", {"ticket_id": 1}, raise_on_error=False)
        assert r.is_error and "PRIVATE" not in str(r)


@pytest.mark.parametrize(
    "row",
    [
        {**LINK, "ID": True},
        {**LINK, "SourceKey": "01"},
        {**LINK, "TargetKey": "2/other"},
        {**LINK, "TargetKey": True},
        {**LINK, "SourceKey": "-1"},
        {**LINK, "SourceKey": "3"},
        {**LINK, "TargetObject": "FAQArticle"},
        {**LINK, "TargetObject": "Ticket"},
        {**LINK, "Type": "x" * 257},
        {**LINK, "TargetKey": "0"},
    ],
)
async def test_malformed_or_unbound_links_fail_before_peer_read(link_api, row):
    state, factory = link_api
    state["links"] = [row]
    from kix_mcp_server.api.errors import KixError

    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_ticket_asset_links(1)
    assert not any("/cmdb/" in r.url.path for r in state["requests"])


@pytest.mark.parametrize(
    "body", [{}, {"Link": LINK}, {"Link": [LINK, LINK]}, {"Link": [{**LINK, "ID": 4}, LINK]}]
)
async def test_invalid_link_pages(link_api, body):
    state, factory = link_api
    state["body"]["links"] = body
    from kix_mcp_server.api.errors import KixError

    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_ticket_asset_links(1)


@pytest.mark.parametrize(
    "route,body",
    [
        ("tickets/1", {"Ticket": {"TicketID": 2, "TicketNumber": "0001", "Title": "x"}}),
        ("tickets/1", {"Ticket": []}),
        ("tickets/1", {}),
        ("cmdb/configitems/2", {"ConfigItem": {"ConfigItemID": 3, "Number": "0002", "Name": "x"}}),
        (
            "cmdb/configitems/2",
            {"ConfigItem": {"ConfigItemID": True, "Number": "0002", "Name": "x"}},
        ),
    ],
)
async def test_source_and_peer_binding(link_api, route, body):
    state, factory = link_api
    state["body"][route] = body
    from kix_mcp_server.api.errors import KixError

    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_ticket_asset_links(1)


async def test_empty_page_limit_and_peer_cache(link_api):
    state, factory = link_api
    from kix_mcp_server.api.errors import KixError

    async with factory() as c:
        state["links"] = []
        assert (await c.list_ticket_asset_links(1)).count == 0
        state["links"] = [LINK, {**LINK, "ID": 4}]
        with pytest.raises(KixError):
            await c.list_ticket_asset_links(1, limit=1)
        state["requests"].clear()
        p = await c.list_ticket_asset_links(1)
        assert p.count == 2
        assert len([r for r in state["requests"] if "/cmdb/" in r.url.path]) == 1
        for i in (True, 0, "1"):
            with pytest.raises(KixError):
                await c.list_ticket_asset_links(i)
            with pytest.raises(KixError):
                await c.list_asset_ticket_links(i)
        for args in ({"limit": 21}, {"limit": True}, {"offset": -1}):
            with pytest.raises(KixError):
                await c.list_ticket_asset_links(1, **args)


@pytest.mark.parametrize(
    "tool,args",
    [
        ("kix_list_ticket_asset_links", {"ticket_id": True}),
        ("kix_list_asset_ticket_links", {"asset_id": "2"}),
        ("kix_list_ticket_asset_links", {"ticket_id": 1, "limit": 21}),
        ("kix_list_asset_ticket_links", {"asset_id": 2, "offset": -1}),
    ],
)
async def test_mcp_validation_before_network(link_api, tool, args):
    state, _ = link_api
    async with Client(create_server()) as c:
        assert (await c.call_tool(tool, args, raise_on_error=False)).is_error
    assert not state["requests"]


async def test_missing_reader_configuration_redacted():
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_ticket_asset_links", {"ticket_id": 1}, raise_on_error=False)
        assert r.is_error and "configuration" in r.content[0].text


async def test_maximum_page_fanout_and_safe_local_failure(link_api, monkeypatch):
    state, factory = link_api
    state["links"] = [{**LINK, "ID": i + 1, "TargetKey": str(i + 2)} for i in range(20)]
    async with factory() as c:
        p = await c.list_ticket_asset_links(1, limit=20)
        assert p.count == 20
    assert len([r for r in state["requests"] if r.method == "GET"]) == 22

    def fail(*args, **kwargs):
        raise OSError("PRIVATE")

    monkeypatch.setattr("kix_mcp_server.tools.links.LinkClient", fail)
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_ticket_asset_links", {"ticket_id": 1}, raise_on_error=False)
        assert r.is_error and "PRIVATE" not in str(r)
