"""Synthetic FAQ category metadata; no article expansion or legacy-number path."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

CATEGORY = dict(
    ID=2,
    Name="Synthetic",
    Fullname="Root::Synthetic",
    ParentID=1,
    ValidID=1,
    Comment="PRIVATE",
    Articles=[{"Field1": "PRIVATE"}],
    SubCategories=[99],
    CreateBy="PRIVATE",
)


@pytest.fixture
def category_api(monkeypatch):
    from kix_mcp_server.api.faq_categories import FAQCategoryClient

    state = dict(
        requests=[], categories=[CATEGORY.copy()], category=CATEGORY.copy(), body={}, status={}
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
        return httpx.Response(
            200,
            json={
                "FAQCategory": state["categories"]
                if route == "system/faq/categories"
                else state["category"]
            },
        )

    reader = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=reader):
        return FAQCategoryClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.faq_categories.FAQCategoryClient", factory)
    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1",
        USERNAME="reader",
        PASSWORD="synthetic",
        FAQ_ENABLED="false",
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    return state, factory


async def test_discover_and_read_with_article_access_disabled(category_api):
    state, _ = category_api
    async with Client(create_server()) as c:
        assert {"kix_list_faq_categories", "kix_get_faq_category"} <= {
            t.name for t in await c.list_tools()
        }
        p = (
            await c.call_tool("kix_list_faq_categories", {"limit": 5, "offset": 10})
        ).structured_content
        assert p["count"] == 1 and p["limit"] == 5 and p["offset"] == 10
        row = p["categories"][0]
        assert (
            row["category_id"] == 2
            and row["parent_id"] == 1
            and row["fullname"] == "Root::Synthetic"
        )
        assert "PRIVATE" not in json.dumps(p) and "SubCategories" not in json.dumps(p)
        r = (await c.call_tool("kix_get_faq_category", {"category_id": 2})).structured_content
        assert r == row
    gets = [r for r in state["requests"] if r.method == "GET"]
    assert [r.url.path for r in gets] == [
        "/api/v1/system/faq/categories",
        "/api/v1/system/faq/categories/2",
    ]
    assert gets[0].url.params["sort"] == "FAQCategory.ID:numeric"
    assert all(
        r.url.params["fields"]
        == (
            "FAQCategory.ID,FAQCategory.Name,FAQCategory.Fullname,"
            "FAQCategory.ParentID,FAQCategory.ValidID"
        )
        for r in gets
    )
    assert all(not r.url.params.get("include") and not r.url.params.get("expand") for r in gets)
    assert all(
        r.method in ("GET", "DELETE") or r.url.path.endswith("/auth") for r in state["requests"]
    )


async def test_empty_and_optional_metadata(category_api):
    state, factory = category_api
    state["categories"] = []
    state["category"] = {"ID": 2}
    async with factory() as c:
        assert (await c.list_categories()).count == 0
        p = await c.get_category(2)
        assert p.name is p.fullname is p.parent_id is p.valid_id is None
        state["category"] = {**CATEGORY, "ParentID": None}
        assert (await c.get_category(2)).parent_id is None


@pytest.mark.parametrize(
    "route,body",
    [
        ("system/faq/categories", {}),
        ("system/faq/categories", {"FAQCategory": CATEGORY}),
        ("system/faq/categories", {"FAQCategory": [CATEGORY, CATEGORY]}),
        ("system/faq/categories", {"FAQCategory": [{**CATEGORY, "ID": 3}, CATEGORY]}),
        ("system/faq/categories/2", {"FAQCategory": {**CATEGORY, "ID": 3}}),
        ("system/faq/categories/2", {"FAQCategory": []}),
        ("system/faq/categories/2", {"FAQCategory": {**CATEGORY, "ID": True}}),
        ("system/faq/categories/2", {"FAQCategory": {**CATEGORY, "ParentID": True}}),
        ("system/faq/categories/2", {"FAQCategory": {**CATEGORY, "Fullname": 42}}),
    ],
)
async def test_invalid_responses(category_api, route, body):
    from kix_mcp_server.api.errors import KixError

    state, factory = category_api
    state["body"][route] = body
    async with factory() as c:
        with pytest.raises(KixError):
            if route.endswith("/2"):
                await c.get_category(2)
            else:
                await c.list_categories()


async def test_low_level_limits(category_api):
    from kix_mcp_server.api.errors import KixError

    state, factory = category_api
    async with factory() as c:
        state["categories"] = [CATEGORY, {**CATEGORY, "ID": 3}]
        with pytest.raises(KixError):
            await c.list_categories(limit=1)
        for args in ({"limit": True}, {"limit": 101}, {"offset": -1}):
            with pytest.raises(KixError):
                await c.list_categories(**args)
        for value in (True, 0, "2"):
            with pytest.raises(KixError):
                await c.get_category(value)


@pytest.mark.parametrize("status", [401, 403, 404, 500])
async def test_http_errors_are_not_empty_success(category_api, status):
    state, _ = category_api
    state["status"] = {"system/faq/categories": status, "system/faq/categories/2": status}
    async with Client(create_server()) as c:
        for name, args in [
            ("kix_list_faq_categories", {}),
            ("kix_get_faq_category", {"category_id": 2}),
        ]:
            r = await c.call_tool(name, args, raise_on_error=False)
            assert r.is_error and "PRIVATE" not in str(r)


@pytest.mark.parametrize(
    "name,args",
    [
        ("kix_list_faq_categories", {"limit": 0}),
        ("kix_list_faq_categories", {"offset": -1}),
        ("kix_get_faq_category", {"category_id": True}),
        ("kix_get_faq_category", {"category_id": "2"}),
    ],
)
async def test_mcp_validation_before_network(category_api, name, args):
    state, _ = category_api
    async with Client(create_server()) as c:
        assert (await c.call_tool(name, args, raise_on_error=False)).is_error
    assert not state["requests"]


async def test_configuration_and_local_errors_redacted(category_api, monkeypatch):
    def fail(*a, **kw):
        raise OSError("PRIVATE")

    monkeypatch.setattr("kix_mcp_server.tools.faq_categories.FAQCategoryClient", fail)
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_faq_categories", {}, raise_on_error=False)
        assert r.is_error and "PRIVATE" not in str(r)


async def test_missing_config_no_network():
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_faq_categories", {}, raise_on_error=False)
        assert r.is_error and "configuration" in r.content[0].text
