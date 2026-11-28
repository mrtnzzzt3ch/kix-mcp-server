"""Synthetic FAQ reads, inert content and known legacy-write activation boundary."""

import json

import httpx
import pytest
from fastmcp import Client
from pydantic import ValidationError

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

FAQ = dict(
    ID=7,
    Number="0007",
    Title="Synthetic FAQ",
    CategoryID=2,
    Language="en",
    Approved=1,
    CustomerVisible=0,
    ValidID=1,
    ContentType="text/html",
    Field1="<p>Symptom</p>",
    Field2='<script>PRIVATE</script><p>Problem</p><img src="https://example.invalid/x">',
    Field3="<p>Solution</p>",
    Field4="PRIVATE",
    Field6="PRIVATE",
    ChangedBy="PRIVATE",
    Attachments="PRIVATE",
)


@pytest.fixture
def faq_api(monkeypatch):
    from kix_mcp_server.api.faq import FAQClient

    state = dict(requests=[], article=FAQ.copy(), articles=[FAQ.copy()], body={}, status={})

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
            json={"FAQArticle": state["articles"] if route == "faq/articles" else state["article"]},
        )

    reader = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=reader):
        return FAQClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.faq.FAQClient", factory)
    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    monkeypatch.setenv("KIX_FAQ_ENABLED", "true")
    return state, factory


async def test_discovery_and_disabled_boundary():
    async with Client(create_server()) as c:
        assert {"kix_list_faq_articles", "kix_search_faq_articles", "kix_get_faq_article"} <= {
            t.name for t in await c.list_tools()
        }
        for name, args in [
            ("kix_list_faq_articles", {}),
            ("kix_search_faq_articles", {"query": "FAQ"}),
            ("kix_get_faq_article", {"article_id": 7}),
        ]:
            r = await c.call_tool(name, args, raise_on_error=False)
            assert r.is_error and "disabled locally" in r.content[0].text


async def test_list_get_projection_and_html(faq_api):
    state, _ = faq_api
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_list_faq_articles", {"limit": 5})).structured_content
        assert p["count"] == 1 and "Field1" not in json.dumps(p) and "Symptom" not in json.dumps(p)
        r = (await c.call_tool("kix_get_faq_article", {"article_id": 7})).structured_content
        assert [s["text"] for s in r["sections"]] == ["Symptom", "Problem", "Solution"]
        assert all(s["status"] == "available" and not s["truncated"] for s in r["sections"])
        assert not r["body_budget_exhausted"]
        assert "PRIVATE" not in json.dumps(r) and "https://" not in json.dumps(r)
    gets = [r for r in state["requests"] if r.method == "GET"]
    assert all(not r.url.params.get("include") for r in gets)
    assert "FAQArticle.Field1" not in gets[0].url.params["fields"]
    assert "FAQArticle.Field3" in gets[1].url.params["fields"]
    assert "FAQArticle.Field6" not in gets[1].url.params["fields"]
    assert all(
        r.method in ("GET", "DELETE") or r.url.path.endswith("/auth") for r in state["requests"]
    )


async def test_search_fixed_filters(faq_api):
    from kix_mcp_server.models.faq import FAQSearch

    state, factory = faq_api
    async with factory() as c:
        p = await c.search_articles(
            FAQSearch(query=' FAQ" ', number=" 0007 ", category_id=2, limit=5, offset=10)
        )
    assert p.count == 1 and p.offset == 10
    r = next(r for r in state["requests"] if r.method == "GET")
    assert r.url.params["sort"] == "FAQArticle.ID:numeric"
    assert json.loads(r.url.params["search"]) == {
        "FAQArticle": {
            "AND": [
                {"Field": "Title", "Operator": "CONTAINS", "Value": 'FAQ"'},
                {"Field": "Number", "Operator": "EQ", "Value": "0007"},
                {"Field": "CategoryID", "Operator": "EQ", "Type": "NUMERIC", "Value": 2},
            ]
        }
    }


@pytest.mark.parametrize("args", [{"query": "FAQ"}, {"number": "0007"}, {"category_id": 2}])
async def test_single_search_conditions(faq_api, args):
    state, _ = faq_api
    async with Client(create_server()) as c:
        assert (await c.call_tool("kix_search_faq_articles", args)).structured_content["count"] == 1


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"query": ""},
        {"query": "\n"},
        {"query": "x\x00"},
        {"query": "x" * 201},
        {"number": "x" * 257},
        {"number": 7},
        {"category_id": True},
        {"category_id": 0},
        {"query": "a", "limit": 101},
        {"query": "a", "offset": -1},
        {"raw": {}},
    ],
)
def test_invalid_search(args):
    from kix_mcp_server.models.faq import FAQSearch

    with pytest.raises(ValidationError):
        FAQSearch(**args)


async def test_plain_missing_unsupported_and_budget(faq_api):
    state, factory = faq_api
    async with factory() as c:
        state["article"] = {**FAQ, "ContentType": "text/plain", "Field1": "a\r\nb", "Field2": None}
        del state["article"]["Field3"]
        p = await c.get_article(7, max_body_chars=2)
        assert p.sections[0].text == "a\n" and p.sections[0].truncated
        assert all(s.status == "missing" and s.text is None for s in p.sections[1:])
        state["article"] = {**FAQ, "ContentType": "application/octet-stream"}
        p = await c.get_article(7)
        assert all(s.status == "unsupported_content_type" and s.text is None for s in p.sections)
        state["article"] = {
            **FAQ,
            "ContentType": "text/plain",
            "Field1": "a" * 15000,
            "Field2": "b" * 10000,
            "Field3": "c",
        }
        p = await c.get_article(7, max_body_chars=20000)
        assert sum(len(s.text or "") for s in p.sections) == 20000 and p.body_budget_exhausted
        assert not p.sections[0].truncated and p.sections[1].truncated and p.sections[2].truncated


@pytest.mark.parametrize(
    "route,body",
    [
        ("faq/articles", {}),
        ("faq/articles", {"FAQArticle": FAQ}),
        ("faq/articles", {"FAQArticle": [FAQ, FAQ]}),
        ("faq/articles", {"FAQArticle": [{**FAQ, "ID": 8}, FAQ]}),
        ("faq/articles/7", {"FAQArticle": {**FAQ, "ID": 8}}),
        ("faq/articles/7", {"FAQArticle": []}),
        ("faq/articles/7", {"FAQArticle": {**FAQ, "ID": True}}),
        ("faq/articles/7", {"FAQArticle": {**FAQ, "Field1": 42}}),
        ("faq/articles/7", {"FAQArticle": {**FAQ, "Number": 42}}),
    ],
)
async def test_invalid_response(faq_api, route, body):
    from kix_mcp_server.api.errors import KixError

    state, factory = faq_api
    state["body"][route] = body
    async with factory() as c:
        with pytest.raises(KixError):
            if route == "faq/articles":
                await c.list_articles()
            else:
                await c.get_article(7)


async def test_limits_and_empty_pages(faq_api):
    from kix_mcp_server.api.errors import KixError

    state, factory = faq_api
    async with factory() as c:
        state["articles"] = []
        assert (await c.list_articles()).count == 0
        state["articles"] = [FAQ, {**FAQ, "ID": 8}]
        with pytest.raises(KixError):
            await c.list_articles(limit=1)
        for args in ({"limit": True}, {"offset": -1}):
            with pytest.raises(KixError):
                await c.list_articles(**args)
        for i in (True, 0, "7"):
            with pytest.raises(KixError):
                await c.get_article(i)
        for n in (True, 0, 20001):
            with pytest.raises(KixError):
                await c.get_article(7, max_body_chars=n)


@pytest.mark.parametrize("status", [401, 403, 404, 500])
async def test_http_failures_redacted(faq_api, status):
    state, _ = faq_api
    state["status"] = {"faq/articles": status, "faq/articles/7": status}
    async with Client(create_server()) as c:
        for tool, args in [
            ("kix_list_faq_articles", {}),
            ("kix_search_faq_articles", {"query": "FAQ"}),
            ("kix_get_faq_article", {"article_id": 7}),
        ]:
            r = await c.call_tool(tool, args, raise_on_error=False)
            assert r.is_error and "PRIVATE" not in str(r)


@pytest.mark.parametrize(
    "tool,args",
    [
        ("kix_search_faq_articles", {}),
        ("kix_list_faq_articles", {"limit": 101}),
        ("kix_get_faq_article", {"article_id": True}),
        ("kix_get_faq_article", {"article_id": 7, "max_body_chars": 0}),
    ],
)
async def test_validation_before_network(faq_api, tool, args):
    state, _ = faq_api
    async with Client(create_server()) as c:
        assert (await c.call_tool(tool, args, raise_on_error=False)).is_error
    assert not state["requests"]


async def test_invalid_policy_configuration_redacted(monkeypatch):
    monkeypatch.setenv("KIX_FAQ_ENABLED", "PRIVATE")
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_faq_articles", {}, raise_on_error=False)
        assert r.is_error and "PRIVATE" not in str(r)


async def test_missing_content_type_and_empty_field(faq_api):
    state, factory = faq_api
    state["article"] = {"ID": 7, "Field1": "", "Field2": "raw"}
    async with factory() as c:
        p = await c.get_article(7)
    assert p.article.title is None and p.article.number is None
    assert p.sections[0].status == "unsupported_content_type"
    assert p.sections[2].status == "missing" and p.content_type is None
    state["article"] = {"ID": 7, "ContentType": "text/plain", "Field1": ""}
    async with factory() as c:
        p = await c.get_article(7)
    assert p.sections[0].text == "" and p.sections[0].status == "available"


async def test_enabled_but_missing_reader_configuration(monkeypatch):
    monkeypatch.setenv("KIX_FAQ_ENABLED", "true")
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_list_faq_articles", {}, raise_on_error=False)
        assert r.is_error and "configuration" in r.content[0].text
