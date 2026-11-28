"""Status-only writes: bound metadata, stale-target guards and durable uncertainty."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server
from kix_mcp_server.writes.service import approve_plan

ARGS = {"ticket_id": 5, "state_id": 4}
TICKET = dict(
    TicketID=5,
    TicketNumber="SYN-5",
    Title="Synthetic",
    QueueID=1,
    StateID=2,
    PriorityID=3,
    TypeID=1,
    Changed="2026-11-28 12:00:00",
    OwnerID=3,
    ResponsibleID=3,
    LockID=2,
    Lock="lock",
)


@pytest.fixture
def states(monkeypatch):
    for key, value in {
        "ENABLED": "true",
        "STATE_CHANGE_ENABLED": "true",
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "writer",
        "PASSWORD": "synthetic",
        "NOTE_CHANNEL_ID": "1",
        "AGENT_SENDER_TYPE_ID": "1",
        "ALLOWED_QUEUE_IDS": "[1]",
        "ALLOWED_STATE_IDS": "[2]",
        "ALLOWED_PRIORITY_IDS": "[3]",
        "ALLOWED_TYPE_IDS": "[1]",
        "ALLOWED_TARGET_STATE_IDS": "[4]",
    }.items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    data = dict(
        requests=[],
        ticket=TICKET.copy(),
        state={"ID": 4, "Name": "closed successful", "TypeID": 3, "ValidID": 1},
        type={"ID": 3, "Name": "closed"},
        patch_status=200,
        result_id="5",
        patched=False,
        after={},
        on_read=None,
    )

    def handler(request):
        data["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "PATCH":
            assert request.url.path == "/api/v1/tickets/5"
            assert json.loads(request.content) == {"Ticket": {"StateID": 4}}
            data["patched"] = True
            if data["patch_status"] == "timeout":
                raise httpx.ReadTimeout("synthetic", request=request)
            return httpx.Response(data["patch_status"], json={"TicketID": data["result_id"]})
        if "/states/types/" in request.url.path:
            return httpx.Response(200, json={"StateType": data["type"]})
        if "/states/" in request.url.path:
            return httpx.Response(200, json={"TicketState": data["state"]})
        ticket = data["ticket"].copy()
        if data["patched"]:
            ticket.update(StateID=4, LockID=1, Lock="unlock")
            ticket.update(data["after"])
        if data["on_read"]:
            data["on_read"]()
        return httpx.Response(200, json={"Ticket": ticket})

    from kix_mcp_server.api.state import TicketStateClient

    monkeypatch.setattr(
        "kix_mcp_server.writes.states.TicketStateClient",
        lambda settings: TicketStateClient(settings, transport=httpx.MockTransport(handler)),
    )
    return data


async def prepare(client):
    return (await client.call_tool("kix_prepare_ticket_state", ARGS)).structured_content


def execute_args(plan):
    return {key: plan[key] for key in ("plan_id", "sha256")}


async def test_state_tools_discovered_before_configuration():
    async with Client(create_server()) as c:
        names = [t.name for t in await c.list_tools()]
        assert "kix_prepare_ticket_state" in names and "kix_set_ticket_state" in names
        for tool, args in [
            ("kix_prepare_ticket_state", ARGS),
            ("kix_set_ticket_state", {"plan_id": "a" * 32, "sha256": "b" * 64}),
        ]:
            r = await c.call_tool(tool, args, raise_on_error=False)
            assert r.is_error and "disabled locally" in r.content[0].text


async def test_state_preview_and_exact_patch_then_cached_receipt(states):
    async with Client(create_server()) as c:
        p = await prepare(c)
        assert p["operation"] == "set_state"
        assert p["target"]["state_id"] == 2 and p["new_state"]["state_id"] == 4
        assert p["new_state"]["name"] == "closed successful"
        assert p["new_state"]["type_name"] == "closed" and p["may_unlock"] is True
        assert not states["patched"]
        approve_plan(p["plan_id"], p["sha256"])
        r = (await c.call_tool("kix_set_ticket_state", execute_args(p))).structured_content
        assert r["ticket_id"] == 5 and r["previous_state_id"] == 2 and r["state_id"] == 4
        assert r["lock_name"] == "unlock" and not r["replayed"]
        count = len(states["requests"])
        replay = (await c.call_tool("kix_set_ticket_state", execute_args(p))).structured_content
        assert replay["replayed"] and len(states["requests"]) == count
        assert sum(r.method == "PATCH" for r in states["requests"]) == 1


@pytest.mark.parametrize(
    "part,change",
    [
        ("state", {"ValidID": 2}),
        ("state", {"ID": 9}),
        ("state", {"TypeID": True}),
        ("type", {"ID": 8}),
        ("type", {"Name": "pending reminder"}),
        ("type", {"Name": "merged"}),
        ("state", {"Name": None}),
        ("ticket", {"LockID": None}),
        ("ticket", {"Changed": None}),
        ("ticket", {"StateID": 4}),
        ("ticket", {"TicketID": 6}),
    ],
)
async def test_preview_rejects_invalid_unavailable_or_unsupported_target(states, part, change):
    states[part].update(change)
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_prepare_ticket_state", ARGS, raise_on_error=False)
    assert r.is_error and not states["patched"]


@pytest.mark.parametrize(
    "change",
    [
        {"ticket_id": True},
        {"ticket_id": 0},
        {"state_id": True},
        {"state_id": 0},
        {"state_id": 9},
        {"owner_id": 1},
    ],
)
async def test_invalid_or_not_allowlisted_arguments_never_connect(states, change):
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_prepare_ticket_state", ARGS | change, raise_on_error=False)
    assert r.is_error and not states["requests"]


@pytest.mark.parametrize(
    "part,change",
    [
        ("ticket", {"Title": "drift"}),
        ("ticket", {"OwnerID": 4}),
        ("ticket", {"ResponsibleID": 4}),
        ("ticket", {"LockID": 1, "Lock": "unlock"}),
        ("ticket", {"Changed": "2026-11-28 12:01:00"}),
        ("state", {"Name": "renamed"}),
        ("state", {"ValidID": 2}),
        ("type", {"Name": "pending auto"}),
    ],
)
async def test_target_or_status_metadata_drift_prevents_patch(states, part, change):
    async with Client(create_server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        states[part].update(change)
        r = await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
    assert r.is_error and not states["patched"]


@pytest.mark.parametrize(
    "failure",
    [
        "timeout",
        403,
        500,
        "wrong_state",
        "wrong_lock",
        "side_effect",
        "invalid_id",
        "wrong_id",
        "missing_id",
        "bool_id",
    ],
)
async def test_uncertain_state_result_blocks_further_patch(states, failure):
    async with Client(create_server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        if failure in ("timeout", 403, 500):
            states["patch_status"] = failure
        elif failure == "wrong_state":
            states["after"] = {"StateID": 2}
        elif failure == "wrong_lock":
            states["after"] = {"Lock": "lock", "LockID": 2}
        elif failure == "side_effect":
            states["after"] = {"OwnerID": 8}
        else:
            states["result_id"] = {
                "invalid_id": "n/a",
                "wrong_id": 6,
                "missing_id": None,
                "bool_id": True,
            }[failure]
        for _ in range(2):
            r = await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
            assert r.is_error
    assert sum(r.method == "PATCH" for r in states["requests"]) == 1


async def test_missing_approval_disabled_and_operation_mismatch_fail_closed(states, monkeypatch):
    async with Client(create_server()) as c:
        p = await prepare(c)
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
        ).is_error
        approve_plan(p["plan_id"], p["sha256"])
        for name in ("kix_create_ticket", "kix_add_ticket_note"):
            assert (await c.call_tool(name, execute_args(p), raise_on_error=False)).is_error
        monkeypatch.setenv("KIX_WRITE_STATE_CHANGE_ENABLED", "false")
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
        ).is_error
    assert not states["patched"]


async def test_expiry_during_preflight_prevents_patch(states, monkeypatch):
    from kix_mcp_server.writes import service

    async with Client(create_server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        states["on_read"] = lambda: monkeypatch.setattr(
            service.time, "time", lambda: p["expires_at"]
        )
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
        ).is_error
    assert not states["patched"]


@pytest.mark.parametrize("kind", ["new", "open"])
async def test_normal_state_does_not_unlock(states, kind):
    states["type"]["Name"] = kind
    states["after"] = {"LockID": 2, "Lock": "lock"}
    async with Client(create_server()) as c:
        p = await prepare(c)
        assert not p["may_unlock"]
        approve_plan(p["plan_id"], p["sha256"])
        assert not (await c.call_tool("kix_set_ticket_state", execute_args(p))).is_error


async def test_normal_state_unexpected_unlock_is_uncertain(states):
    states["type"]["Name"] = "open"
    async with Client(create_server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
        ).is_error


@pytest.mark.parametrize("value", ["0", "05", "-1", "", "5" * 21, 0, False])
def test_malformed_response_identifiers_rejected(value):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.api.state import positive_id

    with pytest.raises(KixError, match="invalid"):
        positive_id(value)


@pytest.mark.parametrize(
    "method, args",
    [
        ("get_state", (True,)),
        ("get_state", (0,)),
        ("set_ticket_state", (0, 4)),
        ("set_ticket_state", (5, True)),
    ],
)
async def test_low_level_id_validation_never_sends_business_request(states, method, args):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.writes.states import TicketStateClient, settings_for_state_change

    async with TicketStateClient(settings_for_state_change()) as client:
        with pytest.raises(KixError, match="positive integer"):
            await getattr(client, method)(*args)
    assert [r.method for r in states["requests"]] == ["POST", "DELETE"]


async def test_ticket_creation_plan_cannot_be_executed_as_state_change(states):
    from kix_mcp_server.writes import service

    p = service.prepare_ticket(
        title="Synthetic", body="Synthetic", queue_id=1, state_id=2, priority_id=3, type_id=1
    )
    approve_plan(p.plan_id, p.sha256)
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_set_ticket_state", {"plan_id": p.plan_id, "sha256": p.sha256}, raise_on_error=False
        )
    assert r.is_error and not states["requests"]


@pytest.mark.parametrize(
    "setting,value", [("STATE_CHANGE_ENABLED", "false"), ("ALLOWED_TARGET_STATE_IDS", "[]")]
)
async def test_local_approval_rechecks_state_optin_and_allowlist(
    states, monkeypatch, setting, value
):
    from kix_mcp_server.api.errors import KixError

    async with Client(create_server()) as c:
        p = await prepare(c)
    monkeypatch.setenv("KIX_WRITE_" + setting, value)
    with pytest.raises(KixError):
        approve_plan(p["plan_id"], p["sha256"])
    assert not states["patched"]


async def test_side_effect_binding_tampering_is_rejected(states):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.writes import service

    async with Client(create_server()) as c:
        p = await prepare(c)
    path = service._path(p["plan_id"])
    data = json.loads(path.read_text())
    data["proposal"]["may_unlock"] = False
    path.write_text(json.dumps(data))
    changed = service.inspect_plan(p["plan_id"])
    with pytest.raises(KixError, match="side-effect"):
        approve_plan(changed.plan_id, changed.sha256)


async def test_approval_and_cached_receipt_integrity(states):
    from kix_mcp_server.writes import service

    async with Client(create_server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        path = service.DIRECTORY / (p["plan_id"] + ".approval.json")
        original = path.read_text()
        data = json.loads(original)
        data["sha256"] = "0" * 64
        path.write_text(json.dumps(data))
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
        ).is_error
        assert not states["patched"]
        path.write_text(original)
        await c.call_tool("kix_set_ticket_state", execute_args(p))
        path = service._path(p["plan_id"])
        data = json.loads(path.read_text())
        data["state_receipt"] = None
        path.write_text(json.dumps(data))
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
        ).is_error


async def test_missing_ticket_identity_is_rejected_before_state_lookup(states, monkeypatch):
    from kix_mcp_server.models.tickets import TicketDetails
    from kix_mcp_server.writes import states as state_service

    original = state_service.TicketStateClient

    def make(settings):
        client = original(settings)

        async def get(_):
            return TicketDetails.model_validate(TICKET | {"TicketID": 6})

        client.get_ticket = get
        return client

    monkeypatch.setattr(state_service, "TicketStateClient", make)
    async with Client(create_server()) as c:
        assert (await c.call_tool("kix_prepare_ticket_state", ARGS, raise_on_error=False)).is_error
    assert [r.method for r in states["requests"]] == ["POST", "DELETE"]


async def test_preview_includes_backend_supplied_previous_state_name(states):
    states["ticket"]["State"] = "open"
    async with Client(create_server()) as c:
        p = await prepare(c)
    assert p["target"]["state_name"] == "open"


async def test_cached_state_receipt_must_match_approved_operation(states):
    from kix_mcp_server.writes import service

    async with Client(create_server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        await c.call_tool("kix_set_ticket_state", execute_args(p))
        path = service._path(p["plan_id"])
        data = json.loads(path.read_text())
        data["state_receipt"]["ticket_id"] = 99
        path.write_text(json.dumps(data))
        result = await c.call_tool("kix_set_ticket_state", execute_args(p), raise_on_error=False)
    assert result.is_error


async def test_uncertain_outcome_blocks_other_already_approved_state_plan(states):
    async with Client(create_server()) as c:
        first = await prepare(c)
        second = await prepare(c)
        for p in (first, second):
            approve_plan(p["plan_id"], p["sha256"])
        states["patch_status"] = "timeout"
        states["after"] = {"StateID": 2}
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(first), raise_on_error=False)
        ).is_error
        states["patched"] = False
        assert (
            await c.call_tool("kix_set_ticket_state", execute_args(second), raise_on_error=False)
        ).is_error
        assert sum(r.method == "PATCH" for r in states["requests"]) == 1
        assert (await c.call_tool("kix_prepare_ticket_state", ARGS, raise_on_error=False)).is_error
    assert sum(r.method == "PATCH" for r in states["requests"]) == 1


async def test_concurrent_approved_plans_share_target_lock(states, monkeypatch):
    import asyncio

    from fastmcp.exceptions import ToolError

    from kix_mcp_server.writes import states as state_service

    async with Client(create_server()) as c:
        first = await prepare(c)
        second = await prepare(c)
    for p in (first, second):
        approve_plan(p["plan_id"], p["sha256"])
    entered, release = asyncio.Event(), asyncio.Event()
    original = state_service.TicketStateClient

    def make(settings):
        client = original(settings)
        get = client.get_ticket

        async def blocked(ticket_id):
            entered.set()
            await release.wait()
            return await get(ticket_id)

        client.get_ticket = blocked
        return client

    monkeypatch.setattr(state_service, "TicketStateClient", make)
    from kix_mcp_server.tools.states import kix_set_ticket_state

    task = asyncio.create_task(kix_set_ticket_state(**execute_args(first)))
    try:
        await asyncio.wait_for(entered.wait(), timeout=2)
        with pytest.raises(ToolError, match="ticket lock"):
            await kix_set_ticket_state(**execute_args(second))
    finally:
        release.set()
        await task
    assert sum(r.method == "PATCH" for r in states["requests"]) == 1


async def test_state_type_route_identifier_can_be_string(states):
    states["type"]["ID"] = "3"
    async with Client(create_server()) as c:
        p = await prepare(c)
    assert p["new_state"]["type_id"] == 3


async def test_status_preview_show_and_approve_cli_are_local(states, capsys):
    from kix_mcp_server.writes import cli

    async with Client(create_server()) as c:
        p = await prepare(c)
    count = len(states["requests"])
    assert cli.main(["show", "--plan-id", p["plan_id"]]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["operation"] == "set_state" and shown["may_unlock"]
    assert cli.main(["approve", "--plan-id", p["plan_id"], "--sha256", p["sha256"]]) == 0
    assert json.loads(capsys.readouterr().out)["approved"]
    assert len(states["requests"]) == count
