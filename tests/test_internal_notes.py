"""Append-only internal notes with bound target preview and independent approval."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.creation import TicketCreateClient
from kix_mcp_server.server import create_server
from kix_mcp_server.writes.service import approve_plan

TICKET = dict(
    TicketID=5,
    TicketNumber="SYN-5",
    Title="Synthetic target",
    QueueID=1,
    StateID=2,
    PriorityID=3,
    TypeID=1,
    Changed="2026-11-28 12:00:00",
)
ARGS = dict(ticket_id=5, subject="Synthetic note", body="Synthetic internal text")


@pytest.fixture
def notes(monkeypatch):
    settings = {
        "ENABLED": "true",
        "NOTES_ENABLED": "true",
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "writer",
        "PASSWORD": "synthetic",
        "NOTE_CHANNEL_ID": "1",
        "AGENT_SENDER_TYPE_ID": "1",
        "ALLOWED_QUEUE_IDS": "[1]",
        "ALLOWED_STATE_IDS": "[2]",
        "ALLOWED_PRIORITY_IDS": "[3]",
        "ALLOWED_TYPE_IDS": "[1]",
    }
    for key, value in settings.items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    state = {
        "requests": [],
        "post_status": 201,
        "target": TICKET.copy(),
        "article": None,
        "bad_article": False,
        "created_id": 9,
        "article_changes": {},
    }

    def handler(request):
        state["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "POST":
            assert request.url.path == "/api/v1/tickets/5/articles"
            state["article"] = json.loads(request.content)["Article"]
            if state["post_status"] == "timeout":
                raise httpx.ReadTimeout("synthetic", request=request)
            return httpx.Response(state["post_status"], json={"ArticleID": state["created_id"]})
        if request.url.path.endswith("/articles/9"):
            article = state["article"] | {"ArticleID": 9, "TicketID": 5}
            article.update(state["article_changes"])
            if state["bad_article"]:
                article["CustomerVisible"] = 1
            return httpx.Response(200, json={"Article": article})
        return httpx.Response(200, json={"Ticket": state["target"]})

    monkeypatch.setattr(
        "kix_mcp_server.writes.notes.TicketCreateClient",
        lambda settings: TicketCreateClient(settings, transport=httpx.MockTransport(handler)),
    )
    return state


async def test_note_preview_reads_and_binds_existing_ticket(notes):
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_prepare_ticket_note", ARGS)
    plan = result.structured_content
    assert plan["target"]["ticket_id"] == 5 and plan["target"]["ticket_number"] == "SYN-5"
    assert plan["target"]["title"] == "Synthetic target"
    assert [r.method for r in notes["requests"]] == ["POST", "GET", "DELETE"]


async def test_note_append_and_cached_repeat(notes):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        args = {key: plan[key] for key in ["plan_id", "sha256"]}
        result = (await client.call_tool("kix_add_ticket_note", args)).structured_content
        repeat = (await client.call_tool("kix_add_ticket_note", args)).structured_content
    assert result["ticket_id"] == 5 and result["article_id"] == 9 and not result["replayed"]
    assert repeat["replayed"]
    writes = [
        r for r in notes["requests"] if r.method == "POST" and not r.url.path.endswith("/auth")
    ]
    assert len(writes) == 1
    article = json.loads(writes[0].content)["Article"]
    assert (
        article["CustomerVisible"] == 0
        and article["DoNotSendEmail"] == 1
        and article["NoAgentNotify"] == 1
    )


@pytest.mark.parametrize(
    "change",
    [
        {"Title": "Changed"},
        {"TicketNumber": "OTHER"},
        {"QueueID": 2},
        {"Changed": "2026-11-28 12:01:00"},
    ],
)
async def test_changed_target_prevents_post(notes, change):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        notes["target"].update(change)
        result = await client.call_tool(
            "kix_add_ticket_note",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error and notes["article"] is None


@pytest.mark.parametrize("failure", ["timeout", 500, "verification"])
async def test_uncertain_note_never_retries(notes, failure):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        notes["post_status"] = failure if failure != "verification" else 201
        notes["bad_article"] = failure == "verification"
        for _ in range(2):
            result = await client.call_tool(
                "kix_add_ticket_note",
                {key: plan[key] for key in ["plan_id", "sha256"]},
                raise_on_error=False,
            )
            assert result.is_error
    assert (
        len(
            [
                r
                for r in notes["requests"]
                if r.method == "POST" and r.url.path.endswith("/articles")
            ]
        )
        == 1
    )


async def test_note_optin_separate_and_wrong_tool_cannot_execute(notes, monkeypatch):
    monkeypatch.setenv("KIX_WRITE_NOTES_ENABLED", "false")
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_prepare_ticket_note", ARGS, raise_on_error=False)
        assert result.is_error and not notes["requests"]
        monkeypatch.setenv("KIX_WRITE_NOTES_ENABLED", "true")
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        result = await client.call_tool(
            "kix_create_ticket",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error and notes["article"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"subject": "x\ninvalid"},
        {"body": " "},
        {"ticket_id": True},
        {"ticket_id": 0},
        {"body": "\x00"},
        {"to": "someone@example.invalid"},
    ],
)
async def test_invalid_note_inputs_never_connect(notes, change):
    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_prepare_ticket_note", ARGS | change, raise_on_error=False
        )
    assert result.is_error and not notes["requests"]


@pytest.mark.parametrize("created_id", [None, True, 0, "9"])
async def test_invalid_article_id_is_uncertain(notes, created_id):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        notes["created_id"] = created_id
        result = await client.call_tool(
            "kix_add_ticket_note",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error and notes["article"] is not None


@pytest.mark.parametrize(
    "changes",
    [
        {"TicketID": 99},
        {"ArticleID": 10},
        {"MimeType": "text/html"},
        {"Subject": "different"},
        {"CustomerVisible": None},
    ],
)
async def test_raw_note_verification_rejects_wrong_article(notes, changes):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        notes["article_changes"] = changes
        result = await client.call_tool(
            "kix_add_ticket_note",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error


async def test_create_plan_cannot_be_used_as_note(notes):
    from kix_mcp_server.writes import service

    plan = service.prepare_ticket(
        title="Synthetic", body="Synthetic", queue_id=1, state_id=2, priority_id=3, type_id=1
    )
    approve_plan(plan.plan_id, plan.sha256)
    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_add_ticket_note",
            {"plan_id": plan.plan_id, "sha256": plan.sha256},
            raise_on_error=False,
        )
    assert result.is_error and not notes["requests"]


async def test_note_approval_binding_and_corrupt_receipt_fail_closed(notes):
    from kix_mcp_server.writes import service

    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        approval = service.DIRECTORY / (plan["plan_id"] + ".approval.json")
        original = approval.read_text()
        data = json.loads(original)
        data["sha256"] = "0" * 64
        approval.write_text(json.dumps(data))
        args = {key: plan[key] for key in ["plan_id", "sha256"]}
        result = await client.call_tool("kix_add_ticket_note", args, raise_on_error=False)
        assert result.is_error and notes["article"] is None
        approval.write_text(original)
        await client.call_tool("kix_add_ticket_note", args)
        path = service._path(plan["plan_id"])
        data = json.loads(path.read_text())
        data["article_id"] = None
        path.write_text(json.dumps(data))
        result = await client.call_tool("kix_add_ticket_note", args, raise_on_error=False)
        assert result.is_error


async def test_disabled_after_preview_prevents_approval(notes, monkeypatch):
    from kix_mcp_server.api.errors import KixError

    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
    monkeypatch.setenv("KIX_WRITE_NOTES_ENABLED", "false")
    with pytest.raises(KixError, match="disabled"):
        approve_plan(plan["plan_id"], plan["sha256"])


@pytest.mark.parametrize(
    "method,ids",
    [
        ("add_internal_note", (True,)),
        ("add_internal_note", (0,)),
        ("verify_internal_note", (5, True)),
        ("verify_internal_note", (-1, 9)),
    ],
)
async def test_low_level_note_ids_are_validated(notes, method, ids):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.models.creation import CreateArticle
    from kix_mcp_server.writes import notes as service
    from kix_mcp_server.writes.config import WriteSettings

    payload = CreateArticle(
        subject="Synthetic",
        body="Synthetic",
        content_type="text/plain; charset=utf-8",
        channel_id=1,
        sender_type_id=1,
        customer_visible=0,
        do_not_send_email=1,
        no_agent_notify=1,
    )
    async with service.TicketCreateClient(WriteSettings()) as client:
        with pytest.raises(KixError, match="positive integer"):
            await getattr(client, method)(*ids, payload)
    assert [r.method for r in notes["requests"]] == ["POST", "DELETE"]


async def test_expiry_during_target_read_prevents_post(notes, monkeypatch):
    from kix_mcp_server.writes import notes as note_service
    from kix_mcp_server.writes import service

    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        original = note_service.snapshot

        def expire_after_snapshot(ticket):
            target = original(ticket)
            monkeypatch.setattr(service.time, "time", lambda: plan["expires_at"])
            return target

        monkeypatch.setattr(note_service, "snapshot", expire_after_snapshot)
        result = await client.call_tool(
            "kix_add_ticket_note",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error and notes["article"] is None
    assert json.loads(service._path(plan["plan_id"]).read_text())["status"] == "planned"


async def test_missing_note_approval_never_posts(notes):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        result = await client.call_tool(
            "kix_add_ticket_note",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error and notes["article"] is None
    assert [r.method for r in notes["requests"]] == ["POST", "GET", "DELETE"]


def test_legacy_creation_proposal_digest_and_storage_remain_compatible(notes):
    import hashlib

    from kix_mcp_server.models.write_plans import StoredTicketPlan
    from kix_mcp_server.writes import service

    preview = service.prepare_ticket(
        title="Synthetic", body="Synthetic", queue_id=1, state_id=2, priority_id=3, type_id=1
    )
    raw = json.loads(service._path(preview.plan_id).read_text())
    raw.pop("article_id")
    assert "operation" not in raw["proposal"]
    expected = hashlib.sha256(
        json.dumps(raw["proposal"], sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    loaded = StoredTicketPlan.model_validate_json(json.dumps(raw))
    assert service.digest(loaded.proposal) == expected == preview.sha256


async def test_local_note_show_exposes_target_before_approval(notes, capsys):
    from kix_mcp_server.writes import cli, service

    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
    before = len(notes["requests"])
    assert cli.main(["show", "--plan-id", plan["plan_id"]]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert preview["operation"] == "add_note"
    assert preview["target"]["ticket_number"] == "SYN-5"
    assert preview["payload"]["Body"] == ARGS["body"]
    assert len(notes["requests"]) == before
    assert not (service.DIRECTORY / (plan["plan_id"] + ".approval.json")).exists()
