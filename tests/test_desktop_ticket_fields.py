"""Ticket field changes in workbench and desktop package: dialog policy, helper, execution."""

import json

import pytest
from fastmcp import Client
from pydantic import ValidationError
from test_desktop_combined import host
from test_dialog_config import values
from test_ticket_fields import fields as fields_fixture
from test_ticket_fields import ids, patches, prepare, refused
from test_workbench_review import tty
from test_workbench_storage import configured, policy

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.dialog_config import parse_writer
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.workbench_review import run_review

fields = fields_fixture

ON = dict(
    ADD_NOTE="false",
    SET_FIELDS="true",
    QUEUE_IDS="1",
    STATE_IDS="2",
    PRIORITY_IDS="3",
    TYPE_IDS="1",
    TARGET_QUEUE_IDS="7",
    TARGET_PRIORITY_IDS="3,4",
    TARGET_OWNER_IDS="8",
)
ARGS = {"ticket_id": 5, "queue_id": 7, "priority_id": 4, "owner_id": 8}


def test_form_builds_a_field_policy_with_only_the_filled_lists():
    profile, errors, _ = parse_writer(values(**ON))
    assert not errors and profile.operations == ("set_fields",)
    ticket = profile.ticket
    assert ticket.allowed_target_queue_ids == (7,)
    assert ticket.allowed_target_priority_ids == (3, 4)
    assert ticket.allowed_target_owner_ids == (8,)
    assert ticket.allowed_target_type_ids == () == ticket.allowed_target_responsible_ids
    stored = profile.model_dump(mode="json")["ticket"]
    assert "allowed_target_type_ids" not in stored and "allowed_target_state_ids" in stored


@pytest.mark.parametrize(
    "change",
    [
        dict(TARGET_QUEUE_IDS="", TARGET_PRIORITY_IDS="", TARGET_OWNER_IDS=""),
        dict(TARGET_QUEUE_IDS="seven"),
        dict(TARGET_OWNER_IDS="8,8"),
        dict(TARGET_RESPONSIBLE_IDS="0"),
    ],
)
def test_missing_or_bad_target_lists_disable_only_field_changes(change):
    profile, errors, _ = parse_writer(values(**(ON | dict(ADD_NOTE="true") | change)))
    assert profile.operations == ("add_note",) and set(errors) == {"set_fields"}
    assert "allowed_target_queue_ids" not in profile.model_dump(mode="json")["ticket"]


def test_state_and_field_targets_are_kept_side_by_side():
    form = values(**(ON | dict(ADD_NOTE="true", SET_STATE="true", TARGET_STATE_IDS="4")))
    profile, errors, _ = parse_writer(form)
    assert not errors and profile.operations == ("add_note", "set_state", "set_fields")
    assert profile.ticket.allowed_target_state_ids == (4,)
    assert profile.ticket.allowed_target_queue_ids == (7,)
    # A broken state list must not take the valid field lists with it, and vice versa.
    profile, errors, _ = parse_writer(form | dict(TARGET_STATE_IDS=""))
    assert profile.operations == ("add_note", "set_fields") and set(errors) == {"set_state"}
    assert profile.ticket.allowed_target_owner_ids == (8,)
    profile, errors, _ = parse_writer(form | dict(TARGET_OWNER_IDS="x"))
    assert profile.operations == ("add_note", "set_state") and set(errors) == {"set_fields"}
    assert profile.ticket.allowed_target_state_ids == (4,)
    assert profile.ticket.allowed_target_queue_ids == ()


def test_field_targets_without_the_switch_grant_nothing():
    profile, errors, _ = parse_writer(values(**(ON | dict(ADD_NOTE="true", SET_FIELDS="false"))))
    assert not errors and profile.operations == ("add_note",)
    assert profile.ticket.allowed_target_queue_ids == ()


def test_profiles_without_field_changes_keep_their_stored_form_and_digest():
    stored = WorkbenchProfile.model_validate_json(json.dumps(policy())).model_dump(mode="json")
    extra = [k for k in stored["ticket"] if k.startswith("allowed_target_") and "state" not in k]
    assert not extra
    assert stored == policy() | {"operations": stored["operations"]}


def test_field_operation_needs_a_ticket_policy_and_a_target_list():
    data = policy()
    data["operations"] = ["set_fields"]
    with pytest.raises(ValidationError, match="target"):
        WorkbenchProfile.model_validate_json(json.dumps(data))
    data["ticket"]["allowed_target_type_ids"] = [2]
    assert WorkbenchProfile.model_validate_json(json.dumps(data)).operations == ("set_fields",)
    data["ticket"]["allowed_queue_ids"] = []
    with pytest.raises(ValidationError, match="ticket policy"):
        WorkbenchProfile.model_validate_json(json.dumps(data))


def field_profile():
    data = policy()
    data["operations"] = ["set_state", "set_fields"]
    data["ticket"].update(
        allowed_target_queue_ids=[7], allowed_target_priority_ids=[4], allowed_target_owner_ids=[8]
    )
    return data


async def test_package_prepares_helper_approves_and_fields_are_written(
    monkeypatch, tmp_path, fields, capsys
):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, **ON)
    async with Client(bootstrap()) as c:
        names = {t.name for t in await c.list_tools()}
        assert {"kix_prepare_ticket_fields", "kix_set_ticket_fields"} <= names
        info = (await c.call_tool("kix_writer_info", {})).structured_content
        assert info["enabled_operations"] == ["set_fields"] and not info["configuration_errors"]
        plan = await prepare(c, **ARGS)
        assert plan["local_binding"]["context_id"] == "lab" and plan["may_notify"] is True
        assert "approval" in await refused(c, "kix_set_ticket_fields", ids(plan))
        assert (tmp_path / f"workbench/writes/{plan['plan_id']}.json").exists()
        before = len(fields["requests"])
        tty(monkeypatch, ["2", "ja"])
        assert run_review([]) == 0
        assert len(fields["requests"]) == before and patches(fields) == 0
        shown = capsys.readouterr().out
        assert "set_fields" in shown and "agent8" in shown and "Service::Second" in shown
        assert "synthetic-writer" not in shown
        receipt = (await c.call_tool("kix_set_ticket_fields", ids(plan))).structured_content
        assert receipt["applied"] == {"queue": 7, "priority": 4, "owner": 8}
        # Not in the dialog lists: refused before any request, as in the native setup.
        count = len(fields["requests"])
        await refused(c, arguments={"ticket_id": 5, "type_id": 2})
        assert len(fields["requests"]) == count
    assert fields["payload"] == {"Ticket": {"QueueID": 7, "PriorityID": 4, "OwnerID": 8}}


async def test_field_operation_not_ticked_stays_disabled(monkeypatch, tmp_path, fields):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, **(ON | dict(ADD_NOTE="true", SET_FIELDS="false")))
    async with Client(bootstrap()) as c:
        assert "disabled" in await refused(c, arguments=ARGS)
    assert not fields["requests"]


async def test_short_list_names_only_the_ticket_id(tmp_path, monkeypatch, fields, capsys):
    from kix_mcp_server.writes import ticket_fields

    configured(tmp_path, monkeypatch, data=field_profile())
    first = await ticket_fields.prepare_fields(ticket_id=5, priority_id=4)
    await ticket_fields.prepare_fields(ticket_id=5, owner_id=8)
    tty(monkeypatch, ["2", first.plan_id, "nein"])
    assert run_review([]) == 1
    listing = capsys.readouterr().out.split("Bereich ticket.")[0]
    assert "set_fields" in listing and "Ticket 5" in listing
    assert "agent8" not in listing and "Synthetic" not in listing
    assert patches(fields) == 0


async def test_offline_approval_rechecks_the_profile_lists(tmp_path, monkeypatch, fields):
    from kix_mcp_server.workbench_config import policy_settings
    from kix_mcp_server.writes import service, ticket_fields

    _, path = configured(tmp_path, monkeypatch, data=field_profile())
    settings = policy_settings("set_fields")
    assert settings.ticket_fields_enabled and settings.allowed_target_owner_ids == (8,)
    assert settings.allowed_target_type_ids == ()
    plan = await ticket_fields.prepare_fields(ticket_id=5, owner_id=8)
    changed = field_profile()
    changed["ticket"]["allowed_target_owner_ids"] = [9]
    path.write_text(json.dumps(changed))
    with pytest.raises(KixError, match="binding"):
        service.approve_plan(plan.plan_id, plan.sha256)
    assert patches(fields) == 0


def test_operator_profile_supplies_the_field_lists(tmp_path):
    path = tmp_path / "operator.json"
    path.write_text(json.dumps(field_profile()))
    path.chmod(0o600)
    blank = dict.fromkeys(
        (
            "NOTE_CHANNEL_ID",
            "AGENT_SENDER_TYPE_ID",
            "QUEUE_IDS",
            "STATE_IDS",
            "PRIORITY_IDS",
            "TYPE_IDS",
        ),
        "",
    )
    form = values(**blank, ADD_NOTE="false", SET_FIELDS="true", PROFILE=str(path))
    profile, errors, source = parse_writer(form)
    assert not errors and source == path and profile.operations == ("set_fields",)
    assert profile.ticket.allowed_target_owner_ids == (8,)
    mixed, errors, _ = parse_writer(form | dict(TARGET_QUEUE_IDS="7"))
    assert mixed is None and errors
