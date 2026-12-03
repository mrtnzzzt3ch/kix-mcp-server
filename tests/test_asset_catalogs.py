"""Fixed CMDB metadata discovery, gates, projection and MCP contracts."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server


@pytest.fixture
def catalog(monkeypatch):
    from kix_mcp_server.api.asset_catalogs import AssetCatalogClient

    monkeypatch.setenv("KIX_ASSET_DISCOVERY_ENABLED", "true")
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    state = dict(requests=[], items=None, status=200)

    def handler(request):
        state["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        assert request.method == "GET"
        if request.url.path.endswith("/classes"):
            envelope = "ConfigItemClass"
            items = [dict(ID=4, Name="Computer", ValidID=1, Comment="private")]
        else:
            envelope = "GeneralCatalogItem"
            cls = json.loads(request.url.params["search"])["GeneralCatalogItem"]["AND"][0]["Value"]
            items = [
                dict(ItemID=16, Name="operational", ValidID=1, Class=cls, Preferences=["private"])
            ]
        return httpx.Response(
            state["status"], json={envelope: items if state["items"] is None else state["items"]}
        )

    monkeypatch.setattr(
        "kix_mcp_server.tools.asset_catalogs.AssetCatalogClient",
        lambda settings: AssetCatalogClient(settings, transport=httpx.MockTransport(handler)),
    )
    return state


@pytest.mark.parametrize(
    "tool",
    [
        "kix_list_asset_classes",
        "kix_list_asset_deployment_states",
        "kix_list_asset_incident_states",
    ],
)
async def test_catalog_mcp_discovery_and_call(catalog, tool):
    async with Client(create_server(modules=("assets",))) as client:
        assert tool in {t.name for t in await client.list_tools()}
        result = await client.call_tool(tool, dict(limit=5, offset=0))
    report = result.structured_content
    assert report["count"] == 1 and report["limit"] == 5
    assert "private" not in json.dumps(report)
    request = catalog["requests"][1]
    assert "include" not in request.url.params
    assert all("." in f for f in request.url.params["fields"].split(","))
    assert len(catalog["requests"]) == 3


async def test_gate_before_credentials_and_network(catalog, monkeypatch):
    monkeypatch.setenv("KIX_ASSET_DISCOVERY_ENABLED", "false")
    monkeypatch.delenv("KIX_PASSWORD")
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_list_asset_classes", {}, raise_on_error=False)
    assert result.is_error and not catalog["requests"]


@pytest.mark.parametrize(
    "items",
    [
        None,
        {},
        [dict(ID=True)],
        [dict(ID=2), dict(ID=1)],
        [dict(ID=1), dict(ID=1)],
        [dict(ID=1)] * 6,
    ],
)
async def test_bad_class_pages_fail_closed(catalog, items):
    # None here means an item with invalid identifier rather than fixture default.
    catalog["items"] = [dict(ID=0)] if items is None else items
    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_list_asset_classes", dict(limit=5), raise_on_error=False
        )
    assert result.is_error


async def test_empty_class_page_is_valid(catalog):
    catalog["items"] = []
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_list_asset_classes", {})
    assert result.structured_content["count"] == 0


@pytest.mark.parametrize("status", [401, 403, 404, 500])
async def test_catalog_errors_are_not_empty_success(catalog, status):
    catalog["status"] = status
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_list_asset_classes", {}, raise_on_error=False)
    assert result.is_error


@pytest.mark.parametrize(
    "item", [dict(ItemID=1, Class="other"), dict(ItemID=True, Class="ITSM::Core::IncidentState")]
)
async def test_status_class_binding(catalog, item):
    catalog["items"] = [item]
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_list_asset_incident_states", {}, raise_on_error=False)
    assert result.is_error


@pytest.mark.parametrize(
    "args", [dict(limit=0), dict(limit=101), dict(offset=-1), dict(limit=True)]
)
async def test_invalid_page_never_authenticates(catalog, args):
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_list_asset_classes", args, raise_on_error=False)
    assert result.is_error and not catalog["requests"]


async def test_direct_catalog_client_validates_arguments(catalog):
    from kix_mcp_server.api.asset_catalogs import AssetCatalogClient
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.config import KixSettings

    client = AssetCatalogClient(KixSettings())
    try:
        with pytest.raises(KixError):
            await client.list_catalog("classes", limit=True)
        with pytest.raises(KixError):
            await client.list_catalog("arbitrary")
    finally:
        await client._http.aclose()
