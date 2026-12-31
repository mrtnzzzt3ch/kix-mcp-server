"""Fixed ticket creation contract: one POST, strict read-back, no retries. Mocks only."""

import json

import httpx
import pytest

from kix_mcp_server.api.creation import TicketCreateClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.creation import CreateArticle, TicketCreatePayload
from kix_mcp_server.writes.config import WriteSettings

TITLE = "Synthetic ticket"
BODY = "Synthetic internal note"
PAYLOAD = TicketCreatePayload(
    title=TITLE,
    queue_id=1,
    state_id=2,
    priority_id=3,
    type_id=1,
    articles=(
        CreateArticle(
            subject=TITLE,
            body=BODY,
            content_type="text/plain; charset=utf-8",
            channel_id=1,
            sender_type_id=1,
            customer_visible=0,
            do_not_send_email=1,
            no_agent_notify=1,
        ),
    ),
)


@pytest.fixture
def backend(monkeypatch):
    for key, value in dict(
        ENABLED="true",
        BASE_URL="https://example.invalid/api/v1",
        USERNAME="writer",
        PASSWORD="synthetic-secret",
        NOTE_CHANNEL_ID="1",
        AGENT_SENDER_TYPE_ID="1",
        ALLOWED_QUEUE_IDS="[1]",
        ALLOWED_STATE_IDS="[2]",
        ALLOWED_PRIORITY_IDS="[3]",
        ALLOWED_TYPE_IDS="[1]",
    ).items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    ticket = dict(
        TicketID=5, TicketNumber="SYN-5", Title=TITLE, QueueID=1, StateID=2, PriorityID=3, TypeID=1
    )
    article = dict(
        ArticleID=1, TicketID=5, Subject=TITLE, Body=BODY, MimeType="text/plain", CustomerVisible=0
    )
    state = dict(
        requests=[], status=201, response={"TicketID": 5}, ticket=ticket, articles=[article]
    )

    def handler(request):
        state["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "POST":
            if state["status"] == "timeout":
                raise httpx.ReadTimeout("synthetic-secret", request=request)
            return httpx.Response(state["status"], json=state["response"])
        if request.url.path.endswith("/articles"):
            return httpx.Response(200, json={"Article": state["articles"]})
        return httpx.Response(200, json={"Ticket": state["ticket"]})

    state["client"] = lambda: TicketCreateClient(
        WriteSettings(), transport=httpx.MockTransport(handler)
    )
    return state


def business_posts(state):
    return [r for r in state["requests"] if r.method == "POST" and r.url.path.endswith("/tickets")]


async def test_exact_payload_is_sent_once_and_session_closed(backend):
    async with backend["client"]() as client:
        assert await client.create_ticket(PAYLOAD) == 5
    assert [r.method for r in backend["requests"]] == ["POST", "POST", "DELETE"]
    assert json.loads(business_posts(backend)[0].content) == {
        "Ticket": PAYLOAD.model_dump(mode="json", by_alias=True)
    }


@pytest.mark.parametrize(
    "status,response",
    [
        (400, {}),
        (403, {}),
        (500, {}),
        (201, {}),
        (201, {"TicketID": True}),
        (201, {"TicketID": 0}),
        ("timeout", {}),
    ],
)
async def test_failed_or_unclear_creation_is_never_retried(backend, status, response):
    backend.update(status=status, response=response)
    async with backend["client"]() as client:
        with pytest.raises(KixError) as error:
            await client.create_ticket(PAYLOAD)
    assert len(business_posts(backend)) == 1
    assert "synthetic-secret" not in str(error.value)
    assert backend["requests"][-1].method == "DELETE"


async def test_matching_ticket_verifies_without_writing(backend):
    async with backend["client"]() as client:
        assert await client.verify_created_ticket(5, PAYLOAD)
    assert not business_posts(backend)


@pytest.mark.parametrize(
    "case",
    ["title", "queue", "body", "extra_article", "no_article", "visible", "missing_flag", "html"],
)
async def test_deviating_ticket_or_article_never_verifies(backend, case):
    article = backend["articles"][0]
    if case == "title":
        backend["ticket"]["Title"] = "Different"
    elif case == "queue":
        backend["ticket"]["QueueID"] = 9
    elif case == "body":
        article["Body"] = "Different"
    elif case == "extra_article":
        backend["articles"] = [article, article | {"ArticleID": 2}]
    elif case == "no_article":
        backend["articles"] = []
    elif case == "visible":
        article["CustomerVisible"] = 1
    elif case == "missing_flag":
        del article["CustomerVisible"]
    else:
        article["MimeType"] = "text/html"
    async with backend["client"]() as client:
        assert not await client.verify_created_ticket(5, PAYLOAD)
