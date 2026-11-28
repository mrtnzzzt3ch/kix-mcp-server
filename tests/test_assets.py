"""Read-only CMDB contracts with bounded projections and backend search filters."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server

ASSET = dict(
    ConfigItemID=7,
    Number="000007",
    Name="Synthetic server",
    ClassID=3,
    Class="Computer",
    CurDeplStateID=12,
    CurDeplState="Production",
    CurInciStateID=21,
    CurInciState="Operational",
    LastVersionID=9,
    CreateTime="2026-11-28 12:00:00",
    ChangeTime="2026-11-28 13:00:00",
)


@pytest.fixture
def assets(monkeypatch):
    for key, value in {
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "reader",
        "PASSWORD": "synthetic",
    }.items():
        monkeypatch.setenv("KIX_" + key, value)
    data = dict(requests=[], items=[ASSET.copy()], detail=ASSET.copy(), status=200)

    def handler(request):
        data["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        assert request.method == "GET"
        if request.url.path == "/api/v1/cmdb/configitems":
            return httpx.Response(data["status"], json={"ConfigItem": data["items"]})
        assert request.url.path == "/api/v1/cmdb/configitems/7"
        return httpx.Response(data["status"], json={"ConfigItem": data["detail"]})

    from kix_mcp_server.api.assets import AssetClient

    monkeypatch.setattr(
        "kix_mcp_server.tools.assets.AssetClient",
        lambda settings: AssetClient(settings, transport=httpx.MockTransport(handler)),
    )
    return data


async def test_assets_discovery_never_loads_configuration():
    async with Client(create_server()) as c:
        tools = {t.name: t for t in await c.list_tools()}
    for name in ("kix_list_assets", "kix_search_assets", "kix_get_asset"):
        assert name in tools
        assert not tools[name].annotations.readOnlyHint  # auth creates a session
        assert not tools[name].annotations.destructiveHint


async def test_asset_list_and_detail_projection(assets):
    assets["detail"].update(
        Data={"Password": "must-not-return"},
        Images=["untrusted"],
        CurrentVersion={"Data": {"Secret": "hidden"}},
    )
    async with Client(create_server()) as c:
        page = (await c.call_tool("kix_list_assets", {"limit": 5, "offset": 2})).structured_content
        detail = (await c.call_tool("kix_get_asset", {"asset_id": 7})).structured_content
    assert page["count"] == 1 and page["limit"] == 5 and page["offset"] == 2
    assert page["assets"][0]["asset_number"] == "000007"
    assert page["assets"][0]["class_name"] == "Computer"
    assert detail["asset_id"] == 7 and detail["last_version_id"] == 9
    assert detail["deployment_state_name"] == "Production"
    assert detail["incident_state_name"] == "Operational"
    assert detail["created_at"] == ASSET["CreateTime"]
    assert "must-not-return" not in json.dumps(detail) and "CurrentVersion" not in detail
    reads = [r for r in assets["requests"] if r.method == "GET"]
    assert len(reads) == 2
    assert reads[0].url.params["sort"] == "ConfigItem.ConfigItemID:numeric"
    assert all(f.startswith("ConfigItem.") for f in reads[0].url.params["fields"].split(","))
    assert all("include" not in r.url.params for r in reads)
    assert [r.method for r in assets["requests"]] == ["POST", "GET", "DELETE"] * 2


async def test_search_filters_are_combined_before_pagination(assets):
    args = dict(
        query=" server ",
        asset_number="000007",
        class_id=3,
        deployment_state_id=12,
        incident_state_id=21,
        limit=5,
        offset=10,
    )
    async with Client(create_server()) as c:
        result = await c.call_tool("kix_search_assets", args)
    assert not result.is_error
    r = next(r for r in assets["requests"] if r.method == "GET")
    search = json.loads(r.url.params["search"])["ConfigItem"]
    assert search["OR"] == [
        {"Field": "Name", "Operator": "CONTAINS", "Value": "server"},
        {"Field": "Number", "Operator": "CONTAINS", "Value": "server"},
    ]
    assert search["AND"] == [
        {"Field": "Number", "Operator": "EQ", "Value": "000007"},
        {"Field": "ClassID", "Operator": "EQ", "Type": "NUMERIC", "Value": 3},
        {"Field": "DeplStateID", "Operator": "EQ", "Type": "NUMERIC", "Value": 12},
        {"Field": "InciStateID", "Operator": "EQ", "Type": "NUMERIC", "Value": 21},
    ]
    assert r.url.params["limit"] == "5" and r.url.params["offset"] == "10"


@pytest.mark.parametrize(
    "key,value",
    [
        ("query", "server"),
        ("asset_number", "000007"),
        ("class_id", 3),
        ("deployment_state_id", 12),
        ("incident_state_id", 21),
    ],
)
async def test_each_search_condition_can_be_used_alone(assets, key, value):
    async with Client(create_server()) as c:
        assert not (await c.call_tool("kix_search_assets", {key: value})).is_error


@pytest.mark.parametrize(
    "name,args",
    [
        ("kix_search_assets", {}),
        ("kix_search_assets", {"query": " "}),
        ("kix_search_assets", {"query": "bad\ntext"}),
        ("kix_search_assets", {"query": "x" * 201}),
        ("kix_search_assets", {"class_id": True}),
        ("kix_search_assets", {"class_id": 0}),
        ("kix_search_assets", {"deployment_state_id": -1}),
        ("kix_search_assets", {"incident_state_id": "21"}),
        ("kix_search_assets", {"search": {"Field": "Password"}}),
        ("kix_list_assets", {"limit": 101}),
        ("kix_list_assets", {"limit": 0}),
        ("kix_list_assets", {"offset": -1}),
        ("kix_list_assets", {"offset": True}),
        ("kix_get_asset", {"asset_id": True}),
        ("kix_get_asset", {"asset_id": 0}),
        ("kix_get_asset", {"asset_id": "7"}),
    ],
)
async def test_invalid_arguments_never_connect(assets, name, args):
    async with Client(create_server()) as c:
        result = await c.call_tool(name, args, raise_on_error=False)
    assert result.is_error and not assets["requests"]


async def test_empty_list_and_unknown_optional_fields(assets):
    assets["items"] = []
    assets["detail"] = {k: ASSET[k] for k in ["ConfigItemID", "Number", "Name", "ClassID"]}
    async with Client(create_server()) as c:
        page = (await c.call_tool("kix_list_assets", {})).structured_content
        detail = (await c.call_tool("kix_get_asset", {"asset_id": 7})).structured_content
    assert page["count"] == 0 and page["assets"] == []
    for key in (
        "class_name",
        "deployment_state_id",
        "deployment_state_name",
        "incident_state_id",
        "incident_state_name",
        "last_version_id",
        "created_at",
        "changed_at",
    ):
        assert detail[key] is None


@pytest.mark.parametrize(
    "items",
    [
        None,
        {},
        [ASSET | {"ConfigItemID": True}],
        [ASSET | {"Number": 7}],
        [ASSET | {"Name": "x" * 4097}],
        [ASSET] * 2,
        [ASSET, ASSET | {"ConfigItemID": 6}],
    ],
)
async def test_malformed_or_duplicate_unsorted_lists_fail_safely(assets, items):
    assets["items"] = items
    async with Client(create_server()) as c:
        result = await c.call_tool("kix_list_assets", {}, raise_on_error=False)
    assert result.is_error and "synthetic" not in result.content[0].text


async def test_server_page_must_respect_limit(assets):
    assets["items"] = [ASSET, ASSET | {"ConfigItemID": 8}]
    async with Client(create_server()) as c:
        assert (await c.call_tool("kix_list_assets", {"limit": 1}, raise_on_error=False)).is_error


@pytest.mark.parametrize(
    "detail", [None, [], ASSET | {"ConfigItemID": 8}, ASSET | {"ClassID": "3"}]
)
async def test_wrong_or_invalid_single_asset_is_not_returned(assets, detail):
    assets["detail"] = detail
    async with Client(create_server()) as c:
        assert (await c.call_tool("kix_get_asset", {"asset_id": 7}, raise_on_error=False)).is_error


@pytest.mark.parametrize("status", [401, 403, 404, 500])
@pytest.mark.parametrize(
    "name,args",
    [
        ("kix_list_assets", {}),
        ("kix_search_assets", {"query": "server"}),
        ("kix_get_asset", {"asset_id": 7}),
    ],
)
async def test_api_failures_are_redacted_and_session_cleaned(assets, status, name, args):
    assets["status"] = status
    async with Client(create_server()) as c:
        result = await c.call_tool(name, args, raise_on_error=False)
    assert result.is_error and "synthetic" not in result.content[0].text
    assert assets["requests"][-1].method == "DELETE"


@pytest.mark.parametrize(
    "method,args,kwargs",
    [
        ("list_assets", (), {"limit": True}),
        ("list_assets", (), {"offset": True}),
        ("list_assets", (), {"limit": 0}),
        ("list_assets", (), {"offset": -1}),
        ("get_asset", (True,), {}),
        ("get_asset", (0,), {}),
        ("get_asset", ("7",), {}),
    ],
)
async def test_low_level_ids_and_page_arguments_are_guarded(assets, method, args, kwargs):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.config import KixSettings
    from kix_mcp_server.tools.assets import AssetClient

    async with AssetClient(KixSettings()) as client:
        with pytest.raises(KixError):
            await getattr(client, method)(*args, **kwargs)
    assert [r.method for r in assets["requests"]] == ["POST", "DELETE"]


async def test_large_static_asset_inventory_pages_without_loss():
    from kix_mcp_server.api.assets import AssetClient
    from kix_mcp_server.config import KixSettings

    settings = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )
    inventory = [ASSET | {"ConfigItemID": i, "Number": f"SYN-{i:06d}"} for i in range(1, 1002)]

    def handler(request):
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        assert request.method == "GET" and request.url.path == "/api/v1/cmdb/configitems"
        start = int(request.url.params["offset"])
        size = int(request.url.params["limit"])
        return httpx.Response(200, json={"ConfigItem": inventory[start : start + size]})

    async with AssetClient(settings, transport=httpx.MockTransport(handler)) as client:
        ids = []
        for offset in range(0, 1100, 100):
            page = await client.list_assets(limit=100, offset=offset)
            assert page.count == len(page.assets) and page.count <= 100
            ids.extend(x.asset_id for x in page.assets)
        assert (await client.list_assets(offset=1100)).assets == []
    assert ids == list(range(1, 1002))


@pytest.mark.parametrize("criteria", [{"query": "MCP"}, {"query": "MCP", "class_id": 3}])
def test_asset_search_wire_groups_contain_only_direct_field_conditions(criteria):
    from kix_mcp_server.models.assets import AssetSearch

    wire = AssetSearch(**criteria).to_search()["ConfigItem"]
    # Common.pm _PrepareFilter iterates Field/Operator conditions, not nested groups.
    assert all(
        "Field" in condition and "Operator" in condition
        for group in wire.values()
        for condition in group
    )
    assert "AND" not in wire or wire["AND"]
