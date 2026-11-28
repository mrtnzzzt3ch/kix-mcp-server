"""Disabled-by-default MCP creation with independently recorded local approval."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.creation import TicketCreateClient
from kix_mcp_server.server import create_server
from kix_mcp_server.writes.service import approve_plan

ARGS = dict(
    title="Synthetic MCP creation",
    body="Synthetic internal note",
    queue_id=1,
    state_id=2,
    priority_id=3,
    type_id=1,
)


@pytest.fixture
def creation(monkeypatch):
    config = {
        "ENABLED": "true",
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "writer",
        "PASSWORD": "synthetic-secret",
        "NOTE_CHANNEL_ID": "1",
        "AGENT_SENDER_TYPE_ID": "1",
        "ALLOWED_QUEUE_IDS": "[1]",
        "ALLOWED_STATE_IDS": "[2]",
        "ALLOWED_PRIORITY_IDS": "[3]",
        "ALLOWED_TYPE_IDS": "[1]",
    }
    for key, value in config.items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    state = {"requests": [], "created": None, "post_status": 201, "wrong_body": False}

    def handler(request):
        state["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "POST":
            state["created"] = json.loads(request.content)["Ticket"]
            if state["post_status"] == "timeout":
                raise httpx.ReadTimeout("synthetic-secret", request=request)
            return httpx.Response(state["post_status"], json={"TicketID": 7})
        ticket = state["created"]
        if request.url.path.endswith("/articles"):
            article = ticket["Articles"][0] | {"ArticleID": 8, "TicketID": 7}
            if state["wrong_body"]:
                article["Body"] = "Different"
            return httpx.Response(200, json={"Article": [article]})
        return httpx.Response(
            200, json={"Ticket": ticket | {"TicketID": 7, "TicketNumber": "SYN-7"}}
        )

    monkeypatch.setattr(
        "kix_mcp_server.writes.service.TicketCreateClient",
        lambda settings: TicketCreateClient(settings, transport=httpx.MockTransport(handler)),
    )
    return state


@pytest.mark.parametrize(
    "name,args",
    [
        ("kix_prepare_ticket", ARGS),
        ("kix_create_ticket", {"plan_id": "a" * 32, "sha256": "b" * 64}),
    ],
)
async def test_creation_disabled_by_default(name, args):
    async with Client(create_server()) as client:
        result = await client.call_tool(name, args, raise_on_error=False)
    assert result.is_error and "disabled" in result.content[0].text


async def test_prepare_never_connects_and_requires_independent_approval(creation):
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_prepare_ticket", ARGS)
        plan = result.structured_content
        assert creation["requests"] == []
        assert plan["payload"]["Articles"][0]["CustomerVisible"] == 0
        blocked = await client.call_tool(
            "kix_create_ticket",
            {"plan_id": plan["plan_id"], "sha256": plan["sha256"]},
            raise_on_error=False,
        )
    assert blocked.is_error and creation["requests"] == []


async def test_approved_creation_and_repeat_sends_only_once(creation):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        result = await client.call_tool(
            "kix_create_ticket", {"plan_id": plan["plan_id"], "sha256": plan["sha256"]}
        )
        repeat = await client.call_tool(
            "kix_create_ticket", {"plan_id": plan["plan_id"], "sha256": plan["sha256"]}
        )
    assert result.structured_content["ticket_id"] == 7
    assert repeat.structured_content["replayed"]
    posts = [
        r for r in creation["requests"] if r.method == "POST" and r.url.path.endswith("/tickets")
    ]
    assert len(posts) == 1
    assert "synthetic-secret" not in json.dumps(plan)


@pytest.mark.parametrize(
    "change",
    [
        {"queue_id": 99},
        {"owner_id": 1},
        {"body": " "},
        {"title": "x\ninvalid"},
        {"queue_id": True},
        {"channel_id": 2},
    ],
)
async def test_invalid_creation_never_connects(creation, change):
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_prepare_ticket", ARGS | change, raise_on_error=False)
    assert result.is_error and not creation["requests"]


@pytest.mark.parametrize("failure", ["timeout", 500, "wrong_body"])
async def test_uncertain_creation_never_repeats(creation, failure):
    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        creation["post_status"] = failure if failure != "wrong_body" else 201
        creation["wrong_body"] = failure == "wrong_body"
        for _ in range(2):
            result = await client.call_tool(
                "kix_create_ticket",
                {"plan_id": plan["plan_id"], "sha256": plan["sha256"]},
                raise_on_error=False,
            )
            assert result.is_error
    assert (
        len(
            [
                r
                for r in creation["requests"]
                if r.method == "POST" and r.url.path.endswith("/tickets")
            ]
        )
        == 1
    )


def test_write_configuration_loads_env_ids(creation):
    from kix_mcp_server.writes.config import WriteSettings

    assert WriteSettings().note_channel_id == 1


@pytest.mark.parametrize(
    "change", ["digest", "writer", "allowlist", "channel", "expired", "approval"]
)
async def test_binding_changes_fail_before_network(creation, monkeypatch, change):
    from pathlib import Path

    from kix_mcp_server.writes import service

    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        sha = plan["sha256"]
        if change == "digest":
            sha = "0" * 64
        elif change == "writer":
            monkeypatch.setenv("KIX_WRITE_USERNAME", "other")
        elif change == "allowlist":
            monkeypatch.setenv("KIX_WRITE_ALLOWED_QUEUE_IDS", "[99]")
        elif change == "channel":
            monkeypatch.setenv("KIX_WRITE_NOTE_CHANNEL_ID", "2")
        elif change == "expired":
            monkeypatch.setattr(service.time, "time", lambda: plan["expires_at"])
        else:
            path = Path(".kix-mcp-writes") / (plan["plan_id"] + ".approval.json")
            data = json.loads(path.read_text())
            data["sha256"] = "0" * 64
            path.write_text(json.dumps(data))
        result = await client.call_tool(
            "kix_create_ticket", {"plan_id": plan["plan_id"], "sha256": sha}, raise_on_error=False
        )
    assert result.is_error and not creation["requests"]


async def test_plan_lock_and_corrupt_identity_are_rejected(creation):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.writes import service

    plan = service.prepare_ticket(**ARGS)
    with service._locked(plan.plan_id):
        with pytest.raises(KixError, match="already in use"):
            approve_plan(plan.plan_id, plan.sha256)
    path = service._path(plan.plan_id)
    data = json.loads(path.read_text())
    data["proposal"]["plan_id"] = "b" * 32
    path.write_text(json.dumps(data))
    with pytest.raises(KixError, match="ID does not match"):
        approve_plan(plan.plan_id, plan.sha256)
    assert not creation["requests"]


async def test_used_plan_cannot_be_approved_again_and_bad_receipt_blocks(creation):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.writes import service

    plan = service.prepare_ticket(**ARGS)
    approve_plan(plan.plan_id, plan.sha256)
    await service.create_ticket(plan.plan_id, plan.sha256)
    with pytest.raises(KixError, match="unused"):
        approve_plan(plan.plan_id, plan.sha256)
    path = service._path(plan.plan_id)
    data = json.loads(path.read_text())
    data["ticket_id"] = None
    path.write_text(json.dumps(data))
    with pytest.raises(KixError, match="no ticket ID"):
        await service.create_ticket(plan.plan_id, plan.sha256)


def test_local_approval_cli_and_module(creation, monkeypatch, capsys):
    import runpy
    import sys

    from kix_mcp_server.writes import cli, service

    plan = service.prepare_ticket(**ARGS)
    assert cli.main(["approve", "--plan-id", plan.plan_id, "--sha256", "0" * 64]) == 2
    assert cli.main(["approve", "--plan-id", plan.plan_id, "--sha256", plan.sha256]) == 0
    assert "synthetic-secret" not in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["kix-write", "--help"])
    with pytest.warns(RuntimeWarning), pytest.raises(SystemExit) as error:
        runpy.run_module("kix_mcp_server.writes.cli", run_name="__main__")
    assert error.value.code == 0
    assert not creation["requests"]


async def test_syntactic_invalid_plan_ids_and_payload_never_touch_paths(creation):
    from pathlib import Path

    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_create_ticket", {"plan_id": "../outside", "sha256": "x"}, raise_on_error=False
        )
    assert result.is_error and not Path(".kix-mcp-writes").exists()
    assert not creation["requests"]


def test_local_operator_can_inspect_exact_plan_before_approval(creation, capsys):
    from pathlib import Path

    from kix_mcp_server.writes import cli, service

    plan = service.prepare_ticket(**ARGS)
    assert cli.main(["show", "--plan-id", plan.plan_id]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["sha256"] == plan.sha256
    assert output["payload"]["Articles"][0]["Body"] == ARGS["body"]
    assert not (Path(".kix-mcp-writes") / (plan.plan_id + ".approval.json")).exists()
    assert not creation["requests"]


def test_installed_cli_shows_plan_without_approval_or_network(creation):
    import subprocess
    import sys
    from pathlib import Path

    from kix_mcp_server.writes import service

    plan = service.prepare_ticket(**ARGS)
    command = str(Path(sys.executable).with_name("kix-write"))
    result = subprocess.run(
        [command, "show", "--plan-id", plan.plan_id], capture_output=True, text=True, timeout=10
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["sha256"] == plan.sha256
    assert not (Path(".kix-mcp-writes") / (plan.plan_id + ".approval.json")).exists()
    assert not creation["requests"]


def test_private_mcp_write_files_are_ignored():
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "check-ignore",
            "--no-index",
            ".kix-mcp-writes/proposal.json",
            ".env.write",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert set(result.stdout.splitlines()) == {".kix-mcp-writes/proposal.json", ".env.write"}


async def test_ticket_plan_expiring_during_login_is_not_sent(creation, monkeypatch):
    from kix_mcp_server.api.creation import TicketCreateClient
    from kix_mcp_server.writes import service

    async with Client(create_server()) as client:
        plan = (await client.call_tool("kix_prepare_ticket", ARGS)).structured_content
        approve_plan(plan["plan_id"], plan["sha256"])
        original = TicketCreateClient.__aenter__

        async def enter_and_expire(self):
            result = await original(self)
            monkeypatch.setattr(service.time, "time", lambda: plan["expires_at"])
            return result

        monkeypatch.setattr(TicketCreateClient, "__aenter__", enter_and_expire)
        result = await client.call_tool(
            "kix_create_ticket",
            {key: plan[key] for key in ["plan_id", "sha256"]},
            raise_on_error=False,
        )
    assert result.is_error and creation["created"] is None
