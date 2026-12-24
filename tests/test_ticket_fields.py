"""Ticket field changes: bound targets, open tickets only, one PATCH, durable uncertainty."""

import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.server import create_server
from kix_mcp_server.writes.service import approve_plan

MODULES = ("ticket_create", "ticket_notes", "ticket_states", "ticket_fields")
ARGS = {"ticket_id": 5, "queue_id": 7, "priority_id": 4, "owner_id": 8}
TICKET = dict(
    TicketID=5,
    TicketNumber="SYN-5",
    Title="Synthetic",
    QueueID=1,
    Queue="Service",
    StateID=2,
    State="open",
    PriorityID=3,
    Priority="3 normal",
    TypeID=1,
    Type="Incident",
    Changed="2026-11-28 12:00:00",
    OwnerID=3,
    Owner="agent3",
    ResponsibleID=3,
    Responsible="agent3",
    LockID=2,
    Lock="lock",
)
ENV = {
    "ENABLED": "true",
    "TICKET_FIELDS_ENABLED": "true",
    "BASE_URL": "https://example.invalid/api/v1",
    "USERNAME": "writer",
    "PASSWORD": "synthetic",
    "NOTE_CHANNEL_ID": "1",
    "AGENT_SENDER_TYPE_ID": "1",
    "ALLOWED_QUEUE_IDS": "[1]",
    "ALLOWED_STATE_IDS": "[2]",
    "ALLOWED_PRIORITY_IDS": "[3]",
    "ALLOWED_TYPE_IDS": "[1]",
    "ALLOWED_TARGET_QUEUE_IDS": "[1,7]",
    "ALLOWED_TARGET_PRIORITY_IDS": "[3,4]",
    "ALLOWED_TARGET_TYPE_IDS": "[1,2]",
    "ALLOWED_TARGET_OWNER_IDS": "[3,8]",
    "ALLOWED_TARGET_RESPONSIBLE_IDS": "[3,9]",
}
ROUTES = {
    "queues": ("Queue", "queue"),
    "priorities": ("Priority", "priority"),
    "types": ("TicketType", "type"),
    "users": ("User", "user"),
}
PATCHED = {
    "QueueID": "QueueID",
    "PriorityID": "PriorityID",
    "TypeID": "TypeID",
    "OwnerID": "OwnerID",
    "ResponsibleID": "ResponsibleID",
}


@pytest.fixture
def fields(monkeypatch):
    for key, value in ENV.items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    data = dict(
        requests=[],
        ticket=TICKET.copy(),
        state={"ID": 2, "Name": "open", "TypeID": 2, "ValidID": 1},
        state_type={"ID": 2, "Name": "open"},
        queue={7: {"QueueID": 7, "Fullname": "Service::Second", "ValidID": 1}},
        priority={4: {"ID": 4, "Name": "4 high", "ValidID": 1}},
        type={2: {"ID": 2, "Name": "Request", "ValidID": 1}},
        user={
            8: {"UserID": 8, "UserLogin": "agent8", "ValidID": 1, "IsAgent": 1},
            9: {"UserID": 9, "UserLogin": "agent9", "ValidID": 1, "IsAgent": 1},
        },
        lookup_status={},
        patch_status=200,
        result_id="5",
        payload=None,
        after={},
        on_read=None,
    )

    def handler(request):
        data["requests"].append(request)
        path = request.url.path
        if path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "PATCH":
            assert path == "/api/v1/tickets/5"
            data["payload"] = json.loads(request.content)
            if data["patch_status"] == "timeout":
                raise httpx.ReadTimeout("synthetic", request=request)
            return httpx.Response(data["patch_status"], json={"TicketID": data["result_id"]})
        assert request.method == "GET"
        if "/states/types/" in path:
            return httpx.Response(200, json={"StateType": data["state_type"]})
        if "/states/" in path:
            return httpx.Response(200, json={"TicketState": data["state"]})
        for segment, (envelope, key) in ROUTES.items():
            if f"/{segment}/" in path:
                assert set(request.url.params["fields"].split(",")) <= {
                    f"{envelope}.{name}"
                    for name in (
                        "QueueID",
                        "Fullname",
                        "ID",
                        "Name",
                        "ValidID",
                        "UserID",
                        "UserLogin",
                        "IsAgent",
                    )
                }
                status = data["lookup_status"].get(key, 200)
                if status != 200:
                    return httpx.Response(status, json={})
                return httpx.Response(200, json={envelope: data[key].get(int(path.split("/")[-1]))})
        assert path == "/api/v1/tickets/5"
        ticket = data["ticket"].copy()
        if data["payload"] is not None and data["patch_status"] == 200:
            ticket.update({PATCHED[k]: v for k, v in data["payload"]["Ticket"].items()})
            ticket.update(data["after"])
        if data["on_read"]:
            data["on_read"]()
        return httpx.Response(200, json={"Ticket": ticket})

    from kix_mcp_server.api.ticket_fields import TicketFieldsClient

    monkeypatch.setattr(
        "kix_mcp_server.writes.ticket_fields.TicketFieldsClient",
        lambda settings: TicketFieldsClient(settings, transport=httpx.MockTransport(handler)),
    )
    return data


def server():
    return create_server(modules=MODULES)


async def prepare(client, **arguments):
    return (
        await client.call_tool("kix_prepare_ticket_fields", arguments or ARGS)
    ).structured_content


async def refused(client, tool="kix_prepare_ticket_fields", arguments=None):
    result = await client.call_tool(tool, arguments or ARGS, raise_on_error=False)
    assert result.is_error
    return result.content[0].text


def ids(plan):
    return {key: plan[key] for key in ("plan_id", "sha256")}


def patches(fields):
    return sum(r.method == "PATCH" for r in fields["requests"])


async def test_module_is_opt_in_and_disabled_by_default(monkeypatch):
    async with Client(create_server()) as c:
        assert "kix_prepare_ticket_fields" not in {t.name for t in await c.list_tools()}
    async with Client(server()) as c:
        names = {t.name for t in await c.list_tools()}
        assert {"kix_prepare_ticket_fields", "kix_set_ticket_fields"} <= names
        assert "disabled locally" in await refused(c)
        text = await refused(c, "kix_set_ticket_fields", {"plan_id": "a" * 32, "sha256": "b" * 64})
        assert "disabled locally" in text
    for key, value in ENV.items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    monkeypatch.setenv("KIX_WRITE_TICKET_FIELDS_ENABLED", "false")
    async with Client(server()) as c:
        assert "field changes are disabled" in await refused(c)


async def test_several_fields_one_plan_one_patch_then_cached_receipt(fields):
    async with Client(server()) as c:
        p = await prepare(c)
        assert p["operation"] == "set_fields" and p["may_notify"] is True
        assert p["target"]["queue_id"] == 1 and p["target"]["queue_name"] == "Service"
        assert p["target"]["owner_login"] == "agent3"
        assert p["current_state"]["type_name"] == "open"
        assert p["changes"] == {
            "queue": {"id": 7, "name": "Service::Second", "valid_id": 1},
            "priority": {"id": 4, "name": "4 high", "valid_id": 1},
            "owner": {"id": 8, "login": "agent8", "valid_id": 1, "is_agent": 1},
        }
        assert patches(fields) == 0
        approve_plan(p["plan_id"], p["sha256"])
        r = (await c.call_tool("kix_set_ticket_fields", ids(p))).structured_content
        assert fields["payload"] == {"Ticket": {"QueueID": 7, "PriorityID": 4, "OwnerID": 8}}
        assert r["ticket_id"] == 5 and r["applied"] == {"queue": 7, "priority": 4, "owner": 8}
        assert r["lock_name"] == "lock" and not r["replayed"]
        count = len(fields["requests"])
        replay = (await c.call_tool("kix_set_ticket_fields", ids(p))).structured_content
        assert replay["replayed"] and len(fields["requests"]) == count
    assert patches(fields) == 1


async def test_priority_and_type_alone_announce_no_notification(fields):
    async with Client(server()) as c:
        p = await prepare(c, ticket_id=5, priority_id=4, type_id=2)
        assert p["may_notify"] is False and set(p["changes"]) == {"priority", "type"}
        approve_plan(p["plan_id"], p["sha256"])
        await c.call_tool("kix_set_ticket_fields", ids(p))
    assert fields["payload"] == {"Ticket": {"TypeID": 2, "PriorityID": 4}}


async def test_responsible_alone_and_string_shaped_backend_ids(fields):
    fields["user"][9] = {"UserID": "9", "UserLogin": "agent9", "ValidID": "1", "IsAgent": "1"}
    async with Client(server()) as c:
        p = await prepare(c, ticket_id=5, responsible_id=9)
        assert p["changes"] == {
            "responsible": {"id": 9, "login": "agent9", "valid_id": 1, "is_agent": 1}
        }
        assert p["may_notify"] is True


async def test_values_already_set_are_left_out_or_refused(fields):
    async with Client(server()) as c:
        p = await prepare(c, ticket_id=5, queue_id=1, priority_id=4)
        assert set(p["changes"]) == {"priority"}
        text = await refused(c, arguments={"ticket_id": 5, "queue_id": 1, "owner_id": 3})
        assert "already has" in text
    assert patches(fields) == 0


@pytest.mark.parametrize(
    "arguments",
    [
        {"ticket_id": 5},
        {"ticket_id": 0, "queue_id": 7},
        {"ticket_id": True, "queue_id": 7},
        {"ticket_id": 5, "queue_id": 9},
        {"ticket_id": 5, "queue_id": True},
        {"ticket_id": 5, "priority_id": 9},
        {"ticket_id": 5, "type_id": 9},
        {"ticket_id": 5, "owner_id": 9},
        {"ticket_id": 5, "responsible_id": 8},
        {"ticket_id": 5, "queue_id": 7, "state_id": 4},
    ],
)
async def test_missing_invalid_or_not_allowlisted_arguments_never_connect(fields, arguments):
    async with Client(server()) as c:
        await refused(c, arguments=arguments)
    assert not fields["requests"]


@pytest.mark.parametrize("name", ["OWNER", "RESPONSIBLE"])
async def test_user_one_cannot_be_allowlisted(fields, monkeypatch, name):
    monkeypatch.setenv(f"KIX_WRITE_ALLOWED_TARGET_{name}_IDS", "[1]")
    async with Client(server()) as c:
        text = await refused(c, arguments={"ticket_id": 5, name.lower() + "_id": 1})
        assert "User 1 is never a target" in text
        # A stray 1 in one list does not disable the other fields.
        assert (await prepare(c, ticket_id=5, priority_id=4))["changes"]["priority"]["id"] == 4
    assert patches(fields) == 0


@pytest.mark.parametrize(
    "kind", ["closed", "Closed successful", "pending reminder", "merged", "removed"]
)
async def test_closed_waiting_merged_or_removed_tickets_are_refused(fields, kind):
    fields["state_type"]["Name"] = kind
    async with Client(server()) as c:
        assert "not changed" in await refused(c)
    assert patches(fields) == 0


async def test_new_tickets_are_accepted(fields):
    fields["state_type"]["Name"] = "new"
    async with Client(server()) as c:
        assert (await prepare(c))["current_state"]["type_name"] == "new"


@pytest.mark.parametrize(
    "part,key,change",
    [
        ("queue", 7, {"ValidID": 2}),
        ("queue", 7, {"QueueID": 8}),
        ("queue", 7, {"Fullname": None}),
        ("queue", 7, {"ValidID": True}),
        ("queue", 7, None),
        ("priority", 4, {"ValidID": 2}),
        ("priority", 4, {"ID": "04"}),
        ("user", 8, {"ValidID": 2}),
        ("user", 8, {"IsAgent": 0}),
        ("user", 8, {"IsAgent": "2"}),
        ("user", 8, {"IsAgent": True}),
        ("user", 8, {"UserID": 9}),
        ("user", 8, {"UserLogin": ""}),
        ("user", 8, None),
        ("ticket", None, {"LockID": None}),
        ("ticket", None, {"Changed": None}),
        ("ticket", None, {"TicketID": 6}),
        ("state", None, {"ValidID": 2}),
    ],
)
async def test_invalid_or_malformed_targets_block_the_preview(fields, part, key, change):
    if key is None:
        fields[part].update(change)
    elif change is None:
        fields[part][key] = None
    else:
        fields[part][key].update(change)
    async with Client(server()) as c:
        text = await refused(c)
    # The ticket was read, and the refusal is about the target or the plan, not the setup.
    assert len(fields["requests"]) > 2 and "disabled" not in text and patches(fields) == 0


@pytest.mark.parametrize(
    "part,status,expected",
    [
        ("queue", 403, "GET /system/ticket/queues/{id}"),
        ("priority", 404, "GET /system/ticket/priorities/{id}"),
        ("user", 403, "GET /system/users/{id}"),
    ],
)
async def test_unreadable_target_names_the_route_the_writer_needs(fields, part, status, expected):
    fields["lookup_status"][part] = status
    async with Client(server()) as c:
        text = await refused(c)
    assert expected in text and f"HTTP {status}" in text and patches(fields) == 0


@pytest.mark.parametrize("status", [401, 500])
async def test_other_lookup_failures_are_not_softened(fields, status):
    fields["lookup_status"]["queue"] = status
    async with Client(server()) as c:
        assert "GET /system" not in await refused(c)
    assert patches(fields) == 0


@pytest.mark.parametrize(
    "part,key,change",
    [
        ("ticket", None, {"Title": "drift"}),
        ("ticket", None, {"PriorityID": 4}),
        ("ticket", None, {"LockID": 1, "Lock": "unlock"}),
        ("ticket", None, {"Changed": "2026-11-28 12:01:00"}),
        ("ticket", None, {"Queue": "Renamed"}),
        ("state_type", None, {"Name": "closed"}),
        ("state", None, {"Name": "renamed"}),
        ("queue", 7, {"Fullname": "Renamed"}),
        ("queue", 7, {"ValidID": 2}),
        ("user", 8, {"UserLogin": "other"}),
        ("user", 8, {"IsAgent": 0}),
    ],
)
async def test_drift_after_preview_prevents_the_patch(fields, part, key, change):
    async with Client(server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        (fields[part] if key is None else fields[part][key]).update(change)
        text = await refused(c, "kix_set_ticket_fields", ids(p))
    assert patches(fields) == 0 and "uncertain" not in text


@pytest.mark.parametrize(
    "failure",
    [
        "timeout",
        403,
        500,
        "partial",
        "side_effect",
        "state_changed",
        "unlocked",
        "invalid_id",
        "wrong_id",
        "missing_id",
    ],
)
async def test_uncertain_result_blocks_every_further_patch_on_the_ticket(fields, failure):
    async with Client(server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        if failure in ("timeout", 403, 500):
            fields["patch_status"] = failure
        elif failure == "partial":
            fields["after"] = {"OwnerID": 3}
        elif failure == "side_effect":
            fields["after"] = {"TypeID": 2}
        elif failure == "state_changed":
            fields["after"] = {"StateID": 4}
        elif failure == "unlocked":
            fields["after"] = {"LockID": 1, "Lock": "unlock"}
        else:
            fields["result_id"] = {"invalid_id": "n/a", "wrong_id": 6, "missing_id": None}[failure]
        for _ in range(2):
            await refused(c, "kix_set_ticket_fields", ids(p))
        assert "unresolved" in await refused(c, arguments={"ticket_id": 5, "type_id": 2})
    assert patches(fields) == 1


async def test_unclear_field_change_also_blocks_state_changes_on_the_ticket(fields, monkeypatch):
    monkeypatch.setenv("KIX_WRITE_STATE_CHANGE_ENABLED", "true")
    monkeypatch.setenv("KIX_WRITE_ALLOWED_TARGET_STATE_IDS", "[4]")
    async with Client(server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        fields["patch_status"] = "timeout"
        await refused(c, "kix_set_ticket_fields", ids(p))
        text = await refused(c, "kix_prepare_ticket_state", {"ticket_id": 5, "state_id": 4})
    assert "unresolved" in text


async def test_missing_approval_and_foreign_plan_kinds_fail_closed(fields, monkeypatch):
    from kix_mcp_server.writes import service

    async with Client(server()) as c:
        p = await prepare(c)
        await refused(c, "kix_set_ticket_fields", ids(p))
        approve_plan(p["plan_id"], p["sha256"])
        monkeypatch.setenv("KIX_WRITE_STATE_CHANGE_ENABLED", "true")
        assert "not a ticket state plan" in await refused(c, "kix_set_ticket_state", ids(p))
        for name in ("kix_create_ticket", "kix_add_ticket_note"):
            await refused(c, name, ids(p))
        other = service.prepare_ticket(
            title="Synthetic", body="Synthetic", queue_id=1, state_id=2, priority_id=3, type_id=1
        )
        approve_plan(other.plan_id, other.sha256)
        text = await refused(
            c, "kix_set_ticket_fields", {"plan_id": other.plan_id, "sha256": other.sha256}
        )
        assert "not a ticket field plan" in text
        await refused(c, "kix_set_ticket_fields", ids(p) | {"sha256": "0" * 64})
        approval = service.directory() / f"{p['plan_id']}.approval.json"
        approval.write_text(json.dumps({"plan_id": p["plan_id"], "sha256": "0" * 64}))
        assert "approval does not match" in await refused(c, "kix_set_ticket_fields", ids(p))
    assert patches(fields) == 0


@pytest.mark.parametrize(
    "setting,value",
    [
        ("TICKET_FIELDS_ENABLED", "false"),
        ("ALLOWED_TARGET_QUEUE_IDS", "[1]"),
        ("ALLOWED_TARGET_OWNER_IDS", "[]"),
        ("ALLOWED_QUEUE_IDS", "[2]"),
    ],
)
async def test_local_approval_and_execution_recheck_switch_and_allowlists(
    fields, monkeypatch, setting, value
):
    async with Client(server()) as c:
        p = await prepare(c)
        q = await prepare(c, ticket_id=5, type_id=2)
        approve_plan(q["plan_id"], q["sha256"])
        monkeypatch.setenv("KIX_WRITE_" + setting, value)
        with pytest.raises(KixError):
            approve_plan(p["plan_id"], p["sha256"])
        # The type-only plan is touched only by the switch and the source-ticket allowlist.
        if setting in ("TICKET_FIELDS_ENABLED", "ALLOWED_QUEUE_IDS"):
            await refused(c, "kix_set_ticket_fields", ids(q))
            assert patches(fields) == 0
        else:
            await c.call_tool("kix_set_ticket_fields", ids(q))
            assert fields["payload"] == {"Ticket": {"TypeID": 2}}


async def test_expiry_before_approval_and_during_preflight(fields, monkeypatch):
    from kix_mcp_server.writes import service

    async with Client(server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        fields["on_read"] = lambda: monkeypatch.setattr(
            service.time, "time", lambda: p["expires_at"]
        )
        assert "expired" in await refused(c, "kix_set_ticket_fields", ids(p))
        with pytest.raises(KixError, match="expired"):
            q = service.inspect_plan(p["plan_id"])
            approve_plan(q.plan_id, q.sha256)
    assert patches(fields) == 0


async def test_confirmed_plan_with_altered_receipt_is_not_replayed(fields, tmp_path, monkeypatch):
    from kix_mcp_server.writes import service

    async with Client(server()) as c:
        p = await prepare(c)
        approve_plan(p["plan_id"], p["sha256"])
        await c.call_tool("kix_set_ticket_fields", ids(p))
        path = service.directory() / f"{p['plan_id']}.json"
        stored = json.loads(path.read_text())
        stored["fields_receipt"]["applied"] = {"queue": 7}
        path.write_text(json.dumps(stored))
        assert "incomplete" in await refused(c, "kix_set_ticket_fields", ids(p))
        del stored["fields_receipt"]
        path.write_text(json.dumps(stored))
        assert "incomplete" in await refused(c, "kix_set_ticket_fields", ids(p))
    assert patches(fields) == 1


async def test_tampered_notification_flag_or_state_binding_is_refused(fields):
    from kix_mcp_server.writes import service

    async with Client(server()) as c:
        p = await prepare(c, ticket_id=5, priority_id=4)
        path = service.directory() / f"{p['plan_id']}.json"
        original = path.read_text()
        for change in (
            lambda d: d["proposal"].update(may_notify=True),
            lambda d: d["proposal"]["current_state"].update(type_name="closed"),
        ):
            stored = json.loads(original)
            change(stored)
            path.write_text(json.dumps(stored))
            sha = service.inspect_plan(p["plan_id"]).sha256
            with pytest.raises(KixError):
                approve_plan(p["plan_id"], sha)
    assert patches(fields) == 0


def test_local_show_prints_the_whole_field_plan(fields, capsys):
    import asyncio

    from kix_mcp_server.writes import ticket_fields
    from kix_mcp_server.writes.cli import main

    preview = asyncio.run(ticket_fields.prepare_fields(ticket_id=5, queue_id=7, owner_id=8))
    before = len(fields["requests"])
    assert main(["show", "--plan-id", preview.plan_id]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["operation"] == "set_fields" and shown["changes"]["owner"]["login"] == "agent8"
    assert shown["sha256"] == preview.sha256 and len(fields["requests"]) == before
    assert main(["approve", "--plan-id", preview.plan_id, "--sha256", preview.sha256]) == 0
    assert "synthetic" not in capsys.readouterr().out.replace("Synthetic", "")


@pytest.mark.parametrize(
    "values",
    [{}, {"state": 4}, {"queue": True}, {"queue": 0}, {"queue": 7, "title": 1}],
)
async def test_low_level_patch_accepts_only_the_five_fields(fields, values):
    from kix_mcp_server.writes.ticket_fields import TicketFieldsClient, settings_for_fields

    async with TicketFieldsClient(settings_for_fields()) as client:
        with pytest.raises(KixError, match="ticket field"):
            await client.patch_fields(5, values)
    assert [r.method for r in fields["requests"]] == ["POST", "DELETE"]


def test_field_changes_need_at_least_one_target():
    from pydantic import ValidationError

    from kix_mcp_server.models.ticket_fields import FieldChanges

    with pytest.raises(ValidationError):
        FieldChanges()


async def test_workbench_profile_without_the_operation_refuses_field_changes(
    fields, tmp_path, monkeypatch
):
    from test_workbench_storage import configured

    configured(tmp_path, monkeypatch)
    async with Client(server()) as c:
        assert "disabled in the workbench profile" in await refused(c)
    assert not fields["requests"]


def test_stored_plans_of_other_kinds_keep_their_serialized_form(fields):
    from kix_mcp_server.models.write_plans import StoredTicketPlan
    from kix_mcp_server.writes import service

    p = service.prepare_ticket(
        title="Synthetic", body="Synthetic", queue_id=1, state_id=2, priority_id=3, type_id=1
    )
    raw = (service.directory() / f"{p.plan_id}.json").read_text()
    assert "fields_receipt" not in raw
    assert StoredTicketPlan.model_validate_json(raw).model_dump_json() == raw


async def test_actual_stdio_process_offers_the_module_only_when_selected():
    import sys

    from fastmcp.client.transports import StdioTransport

    transport = StdioTransport(
        command=sys.executable,
        args=["-m", "kix_mcp_server"],
        env={"KIX_MCP_MODULES": '["ticket_fields"]'},
        keep_alive=False,
    )
    async with Client(transport, timeout=15) as client:
        assert [t.name for t in await client.list_tools()] == [
            "server_info",
            "kix_prepare_ticket_fields",
            "kix_set_ticket_fields",
        ]
        result = await client.call_tool(
            "kix_prepare_ticket_fields", {"ticket_id": 5, "priority_id": 4}, raise_on_error=False
        )
        assert result.is_error and "disabled locally" in result.content[0].text


def test_state_and_note_plans_do_not_gain_a_field_receipt_key():
    from kix_mcp_server.models.states import StateDefinition, StateReceipt
    from kix_mcp_server.models.write_plans import StateProposal, StateTarget, StoredTicketPlan

    target = StateTarget(
        ticket_id=5,
        ticket_number="SYN-5",
        title="Synthetic",
        queue_id=1,
        state_id=2,
        priority_id=3,
        type_id=1,
        changed_at="2026-11-28 12:00:00",
        owner_id=3,
        responsible_id=3,
        lock_id=2,
        lock_name="lock",
    )
    proposal = StateProposal(
        operation="set_state",
        plan_id="a" * 32,
        target_url="https://example.invalid/api/v1",
        writer_login="writer",
        expires_at=1,
        target=target,
        new_state=StateDefinition(state_id=4, name="open", type_id=2, type_name="open", valid_id=1),
        may_unlock=False,
    )
    receipt = StateReceipt(
        plan_id="a" * 32, ticket_id=5, previous_state_id=2, state_id=4, lock_id=2, lock_name="lock"
    )
    for stored in (
        StoredTicketPlan(proposal=proposal),
        StoredTicketPlan(proposal=proposal, status="confirmed", state_receipt=receipt),
    ):
        raw = stored.model_dump_json()
        assert "fields_receipt" not in raw
        again = StoredTicketPlan.model_validate_json(raw)
        assert type(again.proposal) is StateProposal and again.model_dump_json() == raw
