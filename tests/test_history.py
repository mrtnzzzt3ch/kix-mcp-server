"""Synthetic contracts for bounded histories and combined timelines."""

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.client import KixClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server


def history(index=1, **changes):
    return dict(
        HistoryID=index,
        TicketID=1,
        ArticleID=0,
        CreateBy=2,
        CreateTime="2026-11-27 12:00:00",
        HistoryType="StateUpdate",
        HistoryTypeID=1,
        Name="Synthetic state change",
        OwnerID=2,
        PriorityID=3,
        QueueID=1,
        StateID=2,
        TypeID=1,
        **changes,
    )


def article(index=1):
    return dict(
        ArticleID=index,
        TicketID=1,
        CreateTime="2026-11-27 11:00:00",
        Subject="Synthetic",
        Body="x" * 4000,
        MimeType="text/plain",
    )


@pytest.fixture
def backend(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "KIX_BASE_URL=https://example.invalid/api/v1\nKIX_USERNAME=reader\nKIX_PASSWORD=synthetic\n"
    )
    state = {
        "history": [history()],
        "articles": [article()],
        "user": 200,
        "requests": [],
        "payload": None,
    }

    def handler(request):
        state["requests"].append(request)
        endpoint = request.url.path
        if endpoint.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if "/system/users/" in endpoint:
            return httpx.Response(
                state["user"], json={"User": {"UserID": 2, "UserLogin": "reader"}}
            )
        key = "history" if endpoint.endswith("/history") else "articles"
        alias = "History" if key == "history" else "Article"
        start = int(request.url.params["offset"])
        stop = start + int(request.url.params["limit"])
        return httpx.Response(200, json=state["payload"] or {alias: state[key][start:stop]})

    def factory(settings):
        return KixClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.history.KixClient", factory)
    state["client"] = lambda: factory(KixSettings())
    return state


async def test_history_mcp_page_and_actor(backend):
    backend["history"] = [history(i) for i in range(1, 4)]
    async with Client(create_server()) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert not tools["kix_list_ticket_history"].annotations.readOnlyHint
        result = await client.call_tool("kix_list_ticket_history", {"ticket_id": 1, "limit": 2})
    data = result.structured_content
    assert data["count"] == 2 and data["has_more"] and data["next_offset"] == 2
    assert data["entries"][0]["actor_login"] == "reader"
    gets = [r for r in backend["requests"] if r.method == "GET"]
    assert len([r for r in gets if "/users/" in r.url.path]) == 1
    assert gets[0].url.params["sort"] == "History.HistoryID:numeric"
    assert all(f.startswith("History.") for f in gets[0].url.params["fields"].split(","))
    assert backend["requests"][-1].method == "DELETE"


async def test_timeline_automatic_pages_and_global_budget(backend):
    backend["articles"] = [article(i) for i in range(1, 26)]
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_get_ticket_timeline", {"ticket_id": 1})
    data = result.structured_content
    assert data["articles"]["count"] == 25 and not data["articles"]["has_more"]
    assert data["history"]["count"] == 1 and not data["history"]["has_more"]
    assert data["entries"][0]["kind"] == "article"
    assert data["entries"][-1]["kind"] == "history"
    assert (
        sum(len(e["article"]["body"]) for e in data["entries"] if e["kind"] == "article") == 50000
    )
    assert not data["content_complete"]
    assert data["pagination_complete"]


async def test_timeline_has_independent_continuations(backend):
    backend["history"] = [history(i) for i in range(1, 102)]
    backend["articles"] = [article(i) for i in range(1, 22)]
    async with backend["client"]() as client:
        result = await client.get_timeline(1, max_pages=1)
    assert not result.pagination_complete
    assert result.history.next_offset == 100 and result.articles.next_offset == 20
    async with backend["client"]() as client:
        resumed = await client.get_timeline(1, history_offset=100, article_offset=20)
    assert len(resumed.entries) == 2 and resumed.pagination_complete
    assert not resumed.starts_at_beginning


@pytest.mark.parametrize("tool", ["kix_list_ticket_history", "kix_get_ticket_timeline"])
@pytest.mark.parametrize(
    "arguments", [{"ticket_id": 0}, {"ticket_id": True}, {"ticket_id": 1, "extra": 1}]
)
async def test_invalid_mcp_arguments_do_not_connect(backend, tool, arguments):
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error and not backend["requests"]


@pytest.mark.parametrize("tool", ["kix_list_ticket_history", "kix_get_ticket_timeline"])
async def test_missing_config(tool):
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, {"ticket_id": 1}, raise_on_error=False)
    assert result.is_error and "configuration" in result.content[0].text


@pytest.mark.parametrize(
    "payload",
    [
        {"History": [{}]},
        {"History": [dict(history(), TicketID=2)]},
        {"History": [history(), history()]},
        {"History": [dict(history(), CreateTime="bad")]},
    ],
)
async def test_invalid_history_is_sanitized(backend, payload):
    backend["payload"] = payload
    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_list_ticket_history", {"ticket_id": 1}, raise_on_error=False
        )
    assert result.is_error and "KIX returned" in result.content[0].text


@pytest.mark.parametrize(
    "method,kwargs",
    [
        ("list_history", {"ticket_id": True}),
        ("list_history", {"ticket_id": 1, "limit": 101}),
        ("list_history", {"ticket_id": 1, "offset": -1}),
        ("get_timeline", {"ticket_id": 0}),
        ("get_timeline", {"ticket_id": 1, "max_pages": 6}),
        ("get_timeline", {"ticket_id": 1, "article_offset": -1}),
        ("get_timeline", {"ticket_id": 1, "history_offset": -1}),
        ("get_timeline", {"ticket_id": 1, "max_body_chars": 0}),
    ],
)
async def test_direct_validation(backend, method, kwargs):
    async with backend["client"]() as client:
        with pytest.raises(KixError):
            await getattr(client, method)(**kwargs)
    assert [r.method for r in backend["requests"]] == ["POST", "DELETE"]


async def test_missing_actor_and_long_description_are_marked(backend):
    backend["user"] = 403
    backend["history"] = [dict(history(), Name="x" * 2000)]
    async with backend["client"]() as client:
        result = await client.list_history(1)
    assert result.entries[0].actor_login is None
    assert result.entries[0].description_truncated
    assert len(result.entries[0].description) == 1000


async def test_actor_lookup_budget_and_cache(backend):
    backend["history"] = [dict(history(i), CreateBy=i) for i in range(1, 23)]
    async with backend["client"]() as client:
        first = await client.list_history(1)
        await client.list_history(1)
    assert not first.actor_names_complete
    assert len([r for r in backend["requests"] if "/users/" in r.url.path]) == 20


async def test_history_lookahead_must_advance(backend, monkeypatch):
    async with backend["client"]() as client:
        original = client._history_records

        async def repeated(ticket_id, limit, offset):
            return await original(ticket_id, limit, 0)

        monkeypatch.setattr(client, "_history_records", repeated)
        with pytest.raises(KixError, match="did not advance"):
            await client.list_history(1)


async def test_empty_history_with_nonempty_probe_is_rejected(backend, monkeypatch):
    async with backend["client"]() as client:
        original = client._history_records

        async def inconsistent(ticket_id, limit, offset):
            return [] if limit != 1 else await original(ticket_id, limit, offset)

        monkeypatch.setattr(client, "_history_records", inconsistent)
        with pytest.raises(KixError, match="did not advance"):
            await client.list_history(1)


async def test_timeline_rejects_overlapping_history_pages(backend, monkeypatch):
    backend["history"] = [history(i) for i in range(1, 102)]
    async with backend["client"]() as client:
        original = client.list_history

        async def repeated(ticket_id, **kwargs):
            return await original(ticket_id, limit=100, offset=0)

        monkeypatch.setattr(client, "list_history", repeated)
        with pytest.raises(KixError, match="history pages overlap"):
            await client.get_timeline(1)


async def test_timeline_rejects_overlapping_article_pages(backend):
    backend["articles"] = [article(i) for i in range(1, 22)]
    backend["articles"][20] = article(1)
    async with backend["client"]() as client:
        with pytest.raises(KixError, match="article pages overlap"):
            await client.get_timeline(1)


async def test_invalid_article_time_is_safe_mcp_error(backend):
    backend["articles"] = [dict(article(), CreateTime="invalid")]
    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_get_ticket_timeline", {"ticket_id": 1}, raise_on_error=False
        )
    assert result.is_error and "invalid timeline timestamp" in result.content[0].text


async def test_empty_timeline_and_history_only_pages(backend):
    backend["articles"] = []
    backend["history"] = [history(i) for i in range(1, 102)]
    async with backend["client"]() as client:
        result = await client.get_timeline(1)
    assert len(result.entries) == 101 and result.content_complete
    backend["history"] = []
    async with backend["client"]() as client:
        result = await client.get_timeline(1)
    assert not result.entries and result.pagination_complete


async def test_timeline_marks_unavailable_body_and_description(backend):
    backend["articles"] = [dict(article(), MimeType="application/pdf")]
    backend["history"] = [dict(history(), Name="x" * 2000)]
    async with backend["client"]() as client:
        result = await client.get_timeline(1)
    assert not result.content_complete


async def test_uneven_sources_can_resume_using_returned_cursors(backend):
    backend["articles"] = [article(i) for i in range(1, 22)]
    async with backend["client"]() as client:
        first = await client.get_timeline(1, max_pages=1)
        second = await client.get_timeline(
            1,
            history_offset=first.history.next_offset,
            article_offset=first.articles.next_offset,
        )
    assert not first.history.has_more and first.history.next_offset == 1
    assert second.history.count == 0 and second.articles.count == 1
    assert second.pagination_complete


async def test_empty_article_page_with_nonempty_probe_is_rejected(backend, monkeypatch):
    async with backend["client"]() as client:
        original = client.list_articles

        async def inconsistent(ticket_id, **kwargs):
            page = await original(ticket_id, **kwargs)
            if kwargs["limit"] == 20:
                return page.model_copy(update={"articles": [], "count": 0})
            return page

        monkeypatch.setattr(client, "list_articles", inconsistent)
        with pytest.raises(KixError, match="did not advance"):
            await client.get_timeline(1)


async def test_duplicate_articles_within_one_page_are_rejected(backend):
    backend["articles"] = [article(), article()]
    async with backend["client"]() as client:
        with pytest.raises(KixError, match="article pages overlap"):
            await client.get_timeline(1)


async def test_large_timeline_bounds_and_lossless_source_continuation(backend):
    """Exercise all page/lookup/text limits, then collect both sources without gaps."""
    backend["history"] = [dict(history(i), CreateBy=i, Name="x" * 2000) for i in range(1, 1002)]
    backend["articles"] = [article(i) for i in range(1, 242)]
    collected_history, collected_articles = [], []
    history_offset = article_offset = 0
    async with Client(create_server()) as client:
        for portion in range(3):
            result = await client.call_tool(
                "kix_get_ticket_timeline",
                {
                    "ticket_id": 1,
                    "max_pages": 5,
                    "history_offset": history_offset,
                    "article_offset": article_offset,
                },
            )
            data = result.structured_content
            histories = [e["history"] for e in data["entries"] if e["kind"] == "history"]
            articles = [e["article"] for e in data["entries"] if e["kind"] == "article"]
            collected_history.extend(h["history_id"] for h in histories)
            collected_articles.extend(a["article_id"] for a in articles)
            assert sum(len(a["body"]) for a in articles) <= 50000
            assert all(len(h["description"]) <= 1000 for h in histories)
            assert data["snapshot_guaranteed"] is False
            if portion == 0:
                assert len(histories) == 500 and len(articles) == 100
                assert data["history"]["has_more"] and data["articles"]["has_more"]
                assert not data["content_complete"] and not data["actor_names_complete"]
                assert len([r for r in backend["requests"] if "/users/" in r.url.path]) == 20
                assert len(backend["requests"]) == 42
            if portion == 2:
                assert data["pagination_complete"]
                assert len(histories) == 1 and len(articles) == 41
            else:
                assert not data["pagination_complete"]
            history_offset = data["history"]["next_offset"]
            article_offset = data["articles"]["next_offset"]
    assert collected_history == list(range(1, 1002))
    assert collected_articles == list(range(1, 242))
    assert all(r.url.path.endswith("/auth") for r in backend["requests"] if r.method == "POST")
