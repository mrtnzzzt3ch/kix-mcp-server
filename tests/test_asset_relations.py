"""Synthetic asset/asset links: opt-in module, fixed filters, direction and bounded reads."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

LINK = dict(
    ID=3,
    SourceObject="ConfigItem",
    SourceKey="2",
    TargetObject="ConfigItem",
    TargetKey="5",
    Type="DependsOn",
    CreateBy="PRIVATE",
)
SELECTED = ("asset_links",)


@pytest.fixture
def relation_api(monkeypatch):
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
        if route == "links":
            return httpx.Response(200, json={"Link": state["links"]})
        i = int(route.rsplit("/", 1)[-1])
        return httpx.Response(
            200,
            json={
                "ConfigItem": dict(
                    ConfigItemID=i, Number=f"000{i}", Name=f"Synthetic asset {i}", Data="PRIVATE"
                )
            },
        )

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


async def tool_names(**kwargs):
    async with Client(create_server(**kwargs)) as client:
        return [tool.name for tool in await client.list_tools()]


async def test_module_is_opt_in_and_not_callable_by_default(relation_api):
    state, _ = relation_api
    assert "kix_list_asset_relations" not in await tool_names()
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_asset_relations", {"asset_id": 2}, raise_on_error=False)
        assert r.is_error
    assert not state["requests"]
    assert await tool_names(modules=SELECTED) == ["server_info", "kix_list_asset_relations"]


async def test_environment_selection_and_outgoing_relation(relation_api, monkeypatch):
    state, _ = relation_api
    monkeypatch.setenv("KIX_MCP_MODULES", '["asset_links"]')
    async with Client(create_server()) as c:
        tool = {t.name: t for t in await c.list_tools()}["kix_list_asset_relations"]
        assert tool.annotations.openWorldHint is True
        p = (
            await c.call_tool("kix_list_asset_relations", {"asset_id": 2, "limit": 5, "offset": 4})
        ).structured_content
    assert p["count"] == 1 and p["limit"] == 5 and p["offset"] == 4
    assert p["source"] == dict(
        object_type="ConfigItem", object_id=2, number="0002", name="Synthetic asset 2"
    )
    entry = p["links"][0]
    assert entry["direction"] == "outgoing" and entry["link_type"] == "DependsOn"
    assert entry["peer_object"] == "ConfigItem" and entry["peer_id"] == 5
    assert entry["status"] == "resolved" and entry["peer"]["number"] == "0005"
    assert "PRIVATE" not in json.dumps(p)
    gets = [r for r in state["requests"] if r.method == "GET"]
    assert [r.url.path for r in gets] == [
        "/api/v1/cmdb/configitems/2",
        "/api/v1/links",
        "/api/v1/cmdb/configitems/5",
    ]
    links = gets[1]
    assert links.url.params["sort"] == "Link.ID:numeric"
    assert links.url.params["limit"] == "5" and links.url.params["offset"] == "4"
    assert json.loads(links.url.params["search"]) == {
        "Link": {
            "AND": [
                {"Field": "Object", "Operator": "EQ", "Value": "ConfigItem"},
                {"Field": "ObjectID", "Operator": "EQ", "Value": "2"},
            ]
        }
    }
    assert json.loads(links.url.params["filter"]) == {
        "Link": {
            "AND": [
                {"Field": "SourceObject", "Operator": "EQ", "Value": "ConfigItem"},
                {"Field": "TargetObject", "Operator": "EQ", "Value": "ConfigItem"},
            ]
        }
    }
    assert "Type" not in links.url.params["search"]
    assert all(not r.url.params.get("include") for r in gets)
    assert not any("links/types" in r.url.path for r in state["requests"])
    assert all(
        r.method in ("GET", "DELETE") or r.url.path.endswith("/auth") for r in state["requests"]
    )


async def test_incoming_relation(relation_api):
    state, factory = relation_api
    state["links"] = [{**LINK, "SourceKey": 5, "TargetKey": 2}]
    async with factory() as c:
        p = await c.list_asset_asset_links(2)
    assert p.links[0].direction == "incoming" and p.links[0].peer_id == 5


@pytest.mark.parametrize("route", ["cmdb/configitems/2", "links"])
@pytest.mark.parametrize("status", [401, 403, 404, 500])
async def test_source_and_link_failures_are_not_empty_success(relation_api, route, status):
    state, factory = relation_api
    state["status"][route] = status
    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_asset_asset_links(2)
    if route != "links":
        assert not any(r.url.path.endswith("/links") for r in state["requests"])


@pytest.mark.parametrize("status", [403, 404])
async def test_peer_unavailable_keeps_link_and_id(relation_api, status):
    state, factory = relation_api
    state["status"]["cmdb/configitems/5"] = status
    async with factory() as c:
        p = await c.list_asset_asset_links(2)
    link = p.links[0]
    assert link.status == "unavailable" and link.peer_id == 5 and link.peer is None


@pytest.mark.parametrize("status", [401, 500])
async def test_peer_failure_is_not_partial_success(relation_api, status):
    state, _ = relation_api
    state["status"]["cmdb/configitems/5"] = status
    async with Client(create_server(modules=SELECTED)) as c:
        r = await c.call_tool("kix_list_asset_relations", {"asset_id": 2}, raise_on_error=False)
        assert r.is_error and "PRIVATE" not in str(r)


@pytest.mark.parametrize(
    "row",
    [
        {**LINK, "TargetKey": "2"},
        {**LINK, "SourceKey": "5", "TargetKey": "5"},
        {**LINK, "TargetObject": "Ticket"},
        {**LINK, "SourceObject": "Ticket", "SourceKey": "9", "TargetKey": "2"},
        {**LINK, "TargetObject": "FAQArticle"},
        {**LINK, "SourceKey": "02"},
        {**LINK, "TargetKey": True},
        {**LINK, "Type": ""},
        {**LINK, "Type": "x" * 257},
    ],
)
async def test_self_foreign_or_malformed_links_fail_before_peer_read(relation_api, row):
    state, factory = relation_api
    state["links"] = [row]
    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_asset_asset_links(2)
    assert not any(
        r.url.path.startswith("/api/v1/cmdb/configitems/") and not r.url.path.endswith("/2")
        for r in state["requests"]
    )


@pytest.mark.parametrize(
    "body",
    [{}, {"Link": LINK}, {"Link": [LINK, LINK]}, {"Link": [{**LINK, "ID": 4}, LINK]}],
)
async def test_invalid_pages(relation_api, body):
    state, factory = relation_api
    state["body"]["links"] = body
    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_asset_asset_links(2)


@pytest.mark.parametrize(
    "route,body",
    [
        ("cmdb/configitems/2", {"ConfigItem": {"ConfigItemID": 3, "Number": "1", "Name": "x"}}),
        ("cmdb/configitems/2", {"ConfigItem": []}),
        ("cmdb/configitems/5", {"ConfigItem": {"ConfigItemID": 6, "Number": "1", "Name": "x"}}),
    ],
)
async def test_source_and_peer_binding(relation_api, route, body):
    state, factory = relation_api
    state["body"][route] = body
    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_asset_asset_links(2)


async def test_empty_page_cache_and_local_validation(relation_api):
    state, factory = relation_api
    async with factory() as c:
        state["links"] = []
        assert (await c.list_asset_asset_links(2)).count == 0
        state["links"] = [LINK, {**LINK, "ID": 4, "Type": "Normal"}]
        state["requests"].clear()
        p = await c.list_asset_asset_links(2)
        assert p.count == 2
        assert len([r for r in state["requests"] if r.url.path.endswith("/5")]) == 1
        state["requests"].clear()
        for i in (True, 0, "2"):
            with pytest.raises(KixError):
                await c.list_asset_asset_links(i)
        for args in ({"limit": 21}, {"limit": 0}, {"offset": -1}):
            with pytest.raises(KixError):
                await c.list_asset_asset_links(2, **args)
        assert not state["requests"]


@pytest.mark.parametrize(
    "args", [{"asset_id": True}, {"asset_id": "2"}, {"asset_id": 2, "limit": 21}, {"asset_id": 0}]
)
async def test_mcp_validation_before_network(relation_api, args):
    state, _ = relation_api
    async with Client(create_server(modules=SELECTED)) as c:
        assert (await c.call_tool("kix_list_asset_relations", args, raise_on_error=False)).is_error
    assert not state["requests"]


async def test_missing_reader_configuration_redacted():
    async with Client(create_server(modules=SELECTED)) as c:
        r = await c.call_tool("kix_list_asset_relations", {"asset_id": 2}, raise_on_error=False)
        assert r.is_error and "configuration" in r.content[0].text


async def test_maximum_fanout(relation_api):
    state, factory = relation_api
    state["links"] = [{**LINK, "ID": i + 1, "TargetKey": str(i + 10)} for i in range(20)]
    async with factory() as c:
        assert (await c.list_asset_asset_links(2, limit=20)).count == 20
    assert len([r for r in state["requests"] if r.method == "GET"]) == 22


async def test_actual_stdio_process_with_opt_in_module(tmp_path):
    import sys

    from fastmcp.client.transports import StdioTransport

    transport = StdioTransport(
        command=sys.executable,
        args=["-m", "kix_mcp_server"],
        env={"KIX_MCP_MODULES": '["asset_links"]'},
        cwd=str(tmp_path),
        keep_alive=False,
    )
    async with Client(transport, timeout=15) as client:
        assert [t.name for t in await client.list_tools()] == [
            "server_info",
            "kix_list_asset_relations",
        ]
        r = await client.call_tool(
            "kix_list_asset_relations", {"asset_id": 2}, raise_on_error=False
        )
        assert r.is_error and "configuration" in r.content[0].text
