"""Mock-only writer contracts, including failures after a possible creation."""

import httpx
import pytest
from test_seed_plan import ARGS

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.seed import SeedWriter
from kix_mcp_server.seed.config import SeedSettings
from kix_mcp_server.seed.plan import build_plan


@pytest.fixture
def writer_backend():
    plan = build_plan(**ARGS)
    item = plan.items[0]
    state = {
        "posts": 0,
        "requests": [],
        "status": 201,
        "response": {"TicketID": 5},
        "extra_article": False,
        "wrong_body": False,
        "wrong_title": False,
        "duplicate": False,
        "oversized": False,
        "wrong_queue": False,
        "missing_visibility": False,
        "html": False,
    }
    ticket = dict(
        TicketID=5,
        TicketNumber="SYN-5",
        Title=item.expected_title,
        QueueID=1,
        StateID=2,
        PriorityID=3,
        TypeID=1,
        Queue="Synthetic",
        State="open",
        Priority="normal",
    )

    def handler(request):
        state["requests"].append(request)
        endpoint = request.url.path
        if endpoint.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "POST":
            state["posts"] += 1
            if state["status"] == "timeout":
                raise httpx.ReadTimeout("synthetic-secret", request=request)
            return httpx.Response(state["status"], json=state["response"])
        data = ticket | ({"Title": "collision"} if state["wrong_title"] else {})
        data |= {"QueueID": 9} if state["wrong_queue"] else {}
        if endpoint.endswith("/tickets"):
            return httpx.Response(
                200,
                json={
                    "Ticket": [data]
                    * (100 if state["oversized"] else 2 if state["duplicate"] else 1)
                },
            )
        if endpoint.endswith("/articles"):
            article = dict(
                ArticleID=1,
                TicketID=5,
                CreateTime="2026-11-28 12:00:00",
                Subject=item.expected_title,
                Body="wrong" if state["wrong_body"] else item.ticket.articles[0].body,
                MimeType="text/plain",
                CustomerVisible=0,
            )
            if state["missing_visibility"]:
                article.pop("CustomerVisible")
            if state["html"]:
                article["MimeType"] = "text/html"
                article["Body"] = "<p>" + article["Body"] + "</p>"
            return httpx.Response(
                200, json={"Article": [article] * (2 if state["extra_article"] else 1)}
            )
        return httpx.Response(200, json={"Ticket": data})

    settings = SeedSettings(
        _env_file=None,
        base_url=ARGS["target_url"],
        username="example-writer",
        password="synthetic-secret",
    )
    state["client"] = lambda: SeedWriter(settings, transport=httpx.MockTransport(handler))
    return plan, state


async def test_create_exact_payload_and_cleanup(writer_backend):
    import json

    plan, state = writer_backend
    async with state["client"]() as client:
        assert await client.create_seed_ticket(plan.items[0]) == 5
    requests = state["requests"]
    assert [r.method for r in requests] == ["POST", "POST", "DELETE"]
    assert json.loads(requests[1].content) == {
        "Ticket": plan.items[0].ticket.model_dump(mode="json", by_alias=True)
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
async def test_failed_creation_is_never_retried(writer_backend, status, response):
    plan, state = writer_backend
    state.update(status=status, response=response)
    async with state["client"]() as client:
        with pytest.raises(KixError) as error:
            await client.create_seed_ticket(plan.items[0])
    assert state["posts"] == 1
    assert "synthetic-secret" not in str(error.value)
    assert state["requests"][-1].method == "DELETE"


async def test_lookup_and_verify_are_read_only(writer_backend):
    plan, state = writer_backend
    async with state["client"]() as client:
        assert [t.ticket_id for t in await client.find_seed_matches(plan.items[0])] == [5]
        assert await client.verify_seed_ticket(5, plan.items[0])
    assert state["posts"] == 0


@pytest.mark.parametrize("flag", ["wrong_body", "extra_article", "wrong_queue", "wrong_title"])
async def test_wrong_or_partial_ticket_never_verifies(writer_backend, flag):
    plan, state = writer_backend
    state[flag] = True
    async with state["client"]() as client:
        assert not await client.verify_seed_ticket(5, plan.items[0])


@pytest.mark.parametrize("flag", ["oversized", "wrong_title"])
async def test_ambiguous_lookup_aborts(writer_backend, flag):
    plan, state = writer_backend
    state[flag] = True
    async with state["client"]() as client:
        with pytest.raises(KixError):
            await client.find_seed_matches(plan.items[0])


@pytest.mark.parametrize("flag", ["missing_visibility", "html"])
async def test_writer_verification_requires_explicit_internal_plaintext(writer_backend, flag):
    plan, state = writer_backend
    state[flag] = True
    async with state["client"]() as client:
        assert not await client.verify_seed_ticket(5, plan.items[0])
