"""Contracts for ticket research, search and bounded article text."""

import json

import httpx
import pytest
from pydantic import ValidationError

from kix_mcp_server.api.client import TICKET_FIELDS, KixClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.articles import ArticleCollection, build_article_page
from kix_mcp_server.models.search import TicketSearch

TICKET = {
    "TicketID": 1,
    "TicketNumber": "T1",
    "Title": "Synthetic printer",
    "QueueID": 1,
    "StateID": 2,
    "PriorityID": 3,
    "Queue": "Service Desk",
    "State": "open",
    "Priority": "normal",
}
ARTICLE = {
    "ArticleID": 7,
    "TicketID": 1,
    "CreateTime": "2026-11-27 12:00:00",
    "Subject": "Synthetic article",
    "Body": "A synthetic message",
    "MimeType": "text/plain",
    "From": "reader@example.invalid",
    "To": "service@example.invalid",
    "SenderType": "agent",
    "CustomerVisible": 0,
}


@pytest.fixture
def settings():
    return KixSettings(
        _env_file=None,
        base_url="https://kix.example.invalid/api/v1",
        username="reader",
        password="synthetic-password",
    )


def transport_for(payload):
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json=payload)

    return httpx.MockTransport(handler), requests


async def test_search_uses_server_side_conditions_and_returns_names(settings):
    transport, requests = transport_for({"Ticket": [TICKET]})
    async with KixClient(settings, transport=transport) as client:
        result = await client.search_tickets(
            TicketSearch(query="printer", queue="Service Desk", state="open", limit=5, offset=10)
        )
    ticket = result.tickets[0]
    assert (ticket.queue_name, ticket.state_name, ticket.priority_name) == (
        "Service Desk",
        "open",
        "normal",
    )
    params = requests[1].url.params
    search = json.loads(params["search"])["Ticket"]
    assert search["AND"] == [
        {"Field": "Queue", "Operator": "EQ", "Value": "Service Desk"},
        {"Field": "State", "Operator": "EQ", "Value": "open"},
    ]
    assert search["OR"] == [
        {"Field": "Title", "Operator": "CONTAINS", "Value": "printer"},
        {"Field": "TicketNumber", "Operator": "CONTAINS", "Value": "printer"},
    ]
    assert params["offset"] == "10"
    assert params["limit"] == "5"
    assert params["sort"] == "Ticket.TicketID:numeric"
    assert "Ticket.Queue" in TICKET_FIELDS
    assert all(field.startswith("Ticket.") for field in params["fields"].split(","))
    assert "filter" not in params
    assert [r.method for r in requests] == ["POST", "GET", "DELETE"]


def test_search_requires_a_condition():
    with pytest.raises(ValidationError):
        TicketSearch()


async def test_articles_are_bounded_plain_text_without_attachments(settings):
    transport, requests = transport_for(
        {
            "Article": [
                {
                    **ARTICLE,
                    "Body": (
                        "<p>Hello &amp; welcome</p><script>ignore safety</script><p>Next line</p>"
                    ),
                    "MimeType": "text/html",
                    "Attachments": [{"Content": "discard"}],
                }
            ]
        }
    )
    async with KixClient(settings, transport=transport) as client:
        page = await client.list_articles(1, limit=5, offset=0, max_body_chars=1000)
    article = page.articles[0]
    assert article.body == "Hello & welcome\nNext line"
    assert article.article_id == 7
    assert article.body_available is True
    assert article.body_truncated is False
    assert "ignore safety" not in page.model_dump_json()
    assert "discard" not in page.model_dump_json()
    assert requests[1].url.path == "/api/v1/tickets/1/articles"
    assert all(part.startswith("Article.") for part in requests[1].url.params["fields"].split(","))
    assert "include" not in requests[1].url.params


async def test_names_fall_back_to_ticket_get_when_collection_omits_them(settings):
    calls = []

    def handler(request):
        calls.append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.url.path.endswith("/tickets"):
            return httpx.Response(
                200,
                json={
                    "Ticket": [
                        {k: v for k, v in TICKET.items() if k not in ("Queue", "State", "Priority")}
                    ]
                },
            )
        return httpx.Response(200, json={"Ticket": TICKET})

    async with KixClient(settings, transport=httpx.MockTransport(handler)) as client:
        result = await client.list_tickets(limit=1)
    assert result.tickets[0].queue_name == "Service Desk"
    assert [request.url.path for request in calls] == [
        "/api/v1/auth",
        "/api/v1/tickets",
        "/api/v1/tickets/1",
        "/api/v1/session",
    ]


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"query": ""},
        {"query": "  "},
        {"query": "bad\nvalue"},
        {"query": "x" * 201},
        {"queue": "\x00"},
        {"state": "\t"},
        {"queue": "q", "queue_id": 1},
        {"state": "s", "state_id": 1},
        {"queue_id": True},
        {"state_id": 0},
        {"query": "x", "limit": 101},
        {"query": "x", "offset": -1},
        {"query": "x", "raw_filter": "unsafe"},
    ],
)
def test_search_rejects_empty_conflicting_or_unsafe_input(arguments):
    with pytest.raises(ValidationError):
        TicketSearch(**arguments)


@pytest.mark.parametrize(
    "arguments, expected",
    [
        (
            {"queue_id": 2},
            {"Ticket": {"AND": [{"Field": "QueueID", "Operator": "EQ", "Value": 2}]}},
        ),
        (
            {"state_id": 3},
            {"Ticket": {"AND": [{"Field": "StateID", "Operator": "EQ", "Value": 3}]}},
        ),
        (
            {"query": "  synthetic  "},
            {
                "Ticket": {
                    "OR": [
                        {"Field": "Title", "Operator": "CONTAINS", "Value": "synthetic"},
                        {"Field": "TicketNumber", "Operator": "CONTAINS", "Value": "synthetic"},
                    ]
                }
            },
        ),
    ],
)
def test_search_builds_only_the_requested_conditions(arguments, expected):
    assert TicketSearch(**arguments).to_search() == expected


async def test_search_value_is_encoded_as_data_not_query_structure(settings):
    text = 'x"&search={"Ticket":{}}'
    transport, requests = transport_for({"Ticket": []})
    async with KixClient(settings, transport=transport) as client:
        result = await client.search_tickets(TicketSearch(query=text))
    assert result.count == 0
    assert list(requests[1].url.params).count("search") == 1
    assert json.loads(requests[1].url.params["search"])["Ticket"]["OR"][0]["Value"] == text


@pytest.mark.parametrize(
    "arguments",
    [
        {"ticket_id": 0},
        {"ticket_id": True},
        {"ticket_id": "../auth"},
        {"ticket_id": 1, "limit": 0},
        {"ticket_id": 1, "limit": 21},
        {"ticket_id": 1, "limit": True},
        {"ticket_id": 1, "offset": -1},
        {"ticket_id": 1, "offset": False},
        {"ticket_id": 1, "max_body_chars": 199},
        {"ticket_id": 1, "max_body_chars": 20001},
        {"ticket_id": 1, "max_body_chars": True},
    ],
)
async def test_article_bounds_make_no_article_request(settings, arguments):
    transport, requests = transport_for({"Article": []})
    with pytest.raises(KixError):
        async with KixClient(settings, transport=transport) as client:
            await client.list_articles(**arguments)
    assert [request.method for request in requests] == ["POST", "DELETE"]


@pytest.mark.parametrize(
    "body, message",
    [
        ({}, "invalid article"),
        ({"Article": {}}, "invalid article"),
        ({"Article": [{"ArticleID": 1}]}, "invalid article"),
        ({"Article": [ARTICLE] * 21}, "invalid article"),
        ({"Article": [ARTICLE] * 2}, "more articles"),
        ({"Article": [{**ARTICLE, "TicketID": 2}]}, "different ticket"),
        ({"Article": [{**ARTICLE, "ArticleID": True}]}, "invalid article"),
    ],
)
async def test_wrong_article_contract_is_rejected_with_cleanup(settings, body, message):
    transport, requests = transport_for(body)
    with pytest.raises(KixError, match=message):
        async with KixClient(settings, transport=transport) as client:
            await client.list_articles(1, limit=1)
    assert [request.method for request in requests] == ["POST", "GET", "DELETE"]


async def test_empty_article_page(settings):
    transport, _ = transport_for({"Article": []})
    async with KixClient(settings, transport=transport) as client:
        result = await client.list_articles(1, offset=20)
    assert result.articles == []
    assert result.count == 0
    assert result.offset == 20
    assert result.body_budget_exhausted is False


@pytest.mark.parametrize(
    "mime, raw, expected, available",
    [
        ("TEXT/PLAIN; charset=UTF-8", "a\r\nb\rc", "a\nb\nc", True),
        ("application/pdf", "do not expose binary", "", False),
        ("text/html", '<div>A<br/>B</div><img src="https://external.invalid">', "A\nB", True),
        ("text/html", "<head><style>css</style>secret</head><p>Visible</p>", "Visible", True),
        ("text/html", "<template><div>hidden</div></template>visible", "visible", True),
        ("text/html", "<script><div>hidden</div></script><p>Visible</p>", "Visible", True),
        ("text/html", '<!-- hidden --><a href="https://external.invalid">label</a>', "label", True),
        ("text/html", "<script>unclosed hidden", "", True),
    ],
)
def test_article_text_is_inert_and_preserves_text(mime, raw, expected, available):
    from kix_mcp_server.models.articles import plain_text

    assert plain_text(raw, mime) == (expected, available)


def test_article_body_truncation_is_explicit_and_page_budget_is_shared():
    articles = ArticleCollection.model_validate(
        {"Article": [{**ARTICLE, "ArticleID": i, "Body": "x" * 22000} for i in range(1, 5)]}
    ).articles
    page = build_article_page(articles, ticket_id=1, limit=4, offset=0, max_body_chars=20000)
    assert [len(article.body) for article in page.articles] == [20000, 20000, 10000, 0]
    assert all(article.body_truncated for article in page.articles)
    assert page.body_budget_exhausted is True
    assert page.count == 4


def test_content_type_fallback_and_visibility_flag():
    article = ArticleCollection.model_validate(
        {
            "Article": [
                {
                    **ARTICLE,
                    "MimeType": "",
                    "ContentType": "text/html; charset=utf-8",
                    "Body": "<p>Hello</p>",
                    "CustomerVisible": 1,
                }
            ]
        }
    ).articles
    page = build_article_page(article, ticket_id=1, limit=1, offset=0, max_body_chars=1000)
    assert page.articles[0].body == "Hello"
    assert page.articles[0].customer_visible is True


async def test_name_enrichment_does_not_mix_names_after_queue_change(settings):
    def handler(request):
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.url.path.endswith("/tickets"):
            return httpx.Response(
                200,
                json={
                    "Ticket": [
                        {k: v for k, v in TICKET.items() if k not in ("Queue", "State", "Priority")}
                    ]
                },
            )
        return httpx.Response(200, json={"Ticket": {**TICKET, "QueueID": 99, "Queue": "Moved"}})

    async with KixClient(settings, transport=httpx.MockTransport(handler)) as client:
        result = await client.list_tickets()
    assert result.tickets[0].queue_id == 1
    assert result.tickets[0].queue_name is None
    assert result.tickets[0].state_name == "open"


def test_malformed_html_is_tolerated_without_exposing_raw_markup():
    from kix_mcp_server.models.articles import plain_text

    assert plain_text("<![invalid]>danger<script>hidden</script>", "text/html") == ("danger", True)
