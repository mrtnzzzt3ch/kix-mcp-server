"""Package form values are isolated, credential-free policies, never implicit grants."""

import json

import pytest
from test_workbench_storage import policy


def values(**updates):
    return (
        dict(
            BASE_URL="https://writer.example.invalid/api/v1",
            WRITER_CONTEXT="lab",
            WRITER_USERNAME="writer",
            WRITER_PASSWORD="synthetic-writer",
            WRITE_ENABLED="true",
            ADD_NOTE="true",
            NOTE_CHANNEL_ID="1",
            AGENT_SENDER_TYPE_ID="1",
            QUEUE_IDS="1",
            STATE_IDS="2",
            PRIORITY_IDS="3",
            TYPE_IDS="1",
        )
        | updates
    )


def test_plain_form_builds_same_profile_without_password():
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, source = parse_writer(values())
    assert not errors and source is None
    assert p.operations == ("add_note",)
    assert p.ticket.allowed_state_ids == (2,)
    assert "synthetic-writer" not in p.model_dump_json()


@pytest.mark.parametrize("raw", ["false", "", None])
def test_disabled_ignores_invalid_writer_fields(raw):
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(
        values(WRITE_ENABLED=raw, PROFILE="/never/read", QUEUE_IDS="garbage")
    )
    assert p is None and not errors


@pytest.mark.parametrize(
    "change",
    [
        dict(ADD_NOTE="yes"),
        dict(WRITE_ENABLED="yes"),
        dict(WRITER_PASSWORD=""),
        dict(WRITER_USERNAME=""),
        dict(BASE_URL="http://invalid/"),
        dict(WRITER_CONTEXT="../bad"),
    ],
)
def test_invalid_writer_does_not_raise_or_leak(change):
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(values(**change))
    assert p is None and errors
    assert "synthetic-writer" not in json.dumps(errors)


@pytest.mark.parametrize(
    "raw", ["0", "-1", "1,,2", "one", "1,1", ",1", "1,", ",".join(str(i) for i in range(1, 102))]
)
def test_bad_csv_blocks_only_affected_operations(raw):
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(
        values(
            QUEUE_IDS=raw,
            CREATE_ASSET="true",
            ASSET_FIELDS="4:General.Vendor",
            DEPLOYMENT_STATE_IDS="16",
            INCIDENT_STATE_IDS="1",
        )
    )
    assert p.operations == ("create_asset",)
    assert set(errors) == {"add_note"}


def test_asset_mapping_and_states():
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(
        values(
            SET_STATE="true",
            TARGET_STATE_IDS="4, 6",
            UPDATE_ASSET="true",
            ASSET_FIELDS="4:General.Model,Software.OS;5:General.Name",
            DEPLOYMENT_STATE_IDS="16",
            INCIDENT_STATE_IDS="1",
        )
    )
    assert not errors
    assert p.asset.fields["4"] == ("General.Model", "Software.OS")
    assert p.ticket.allowed_target_state_ids == (4, 6)


@pytest.mark.parametrize(
    "raw",
    [
        "4:General.Model;4:General.Name",
        "General.Model",
        "4:",
        "4:Bad.*",
        "4:General.Model;",
        "0:General.Model",
    ],
)
def test_bad_asset_profile_keeps_notes(raw):
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(
        values(
            CREATE_ASSET="true", ASSET_FIELDS=raw, DEPLOYMENT_STATE_IDS="16", INCIDENT_STATE_IDS="1"
        )
    )
    assert p.operations == ("add_note",)
    assert set(errors) == {"create_asset"}


def test_no_selected_operations():
    from kix_mcp_server.dialog_config import parse_writer

    assert parse_writer(values(ADD_NOTE="false"))[:2] == (None, {})


def test_expert_profile_is_not_an_activation_switch(tmp_path):
    from kix_mcp_server.dialog_config import parse_writer

    path = tmp_path / "profile.json"
    path.write_text(json.dumps(policy()))
    path.chmod(0o600)
    p, errors, source = parse_writer(
        values(
            PROFILE=str(path),
            QUEUE_IDS="",
            STATE_IDS="",
            PRIORITY_IDS="",
            TYPE_IDS="",
            NOTE_CHANNEL_ID="",
            AGENT_SENDER_TYPE_ID="",
        )
    )
    assert not errors and p.operations == ("add_note",) and source == path
    assert len(json.loads(path.read_text())["operations"]) == 5
    for updates in (
        dict(PROFILE="relative"),
        dict(WRITER_CONTEXT="other"),
        dict(WRITER_USERNAME="different"),
        dict(BASE_URL="https://other.example.invalid/api/v1"),
        dict(QUEUE_IDS="99"),
    ):
        p, errors, _ = parse_writer(
            values(
                PROFILE=str(path),
                QUEUE_IDS="",
                STATE_IDS="",
                PRIORITY_IDS="",
                TYPE_IDS="",
                NOTE_CHANNEL_ID="",
                AGENT_SENDER_TYPE_ID="",
            )
            | updates
        )
        assert p is None and errors


def test_target_status_typo_does_not_block_note():
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(values(SET_STATE="true", TARGET_STATE_IDS="not-a-number"))
    assert p.operations == ("add_note",) and set(errors) == {"set_state"}


def test_multiple_channel_ids_are_not_silently_truncated():
    from kix_mcp_server.dialog_config import parse_writer

    p, errors, _ = parse_writer(values(NOTE_CHANNEL_ID="1,2"))
    assert p is None and "add_note" in errors


@pytest.mark.parametrize("operations", [[], ["create_asset"]])
def test_expert_ceiling_and_asset_only(tmp_path, operations):
    from kix_mcp_server.dialog_config import POLICY_KEYS, parse_writer

    data = policy()
    data["operations"] = operations
    path = tmp_path / "expert.json"
    path.write_text(json.dumps(data))
    path.chmod(0o600)
    p, errors, _ = parse_writer(
        values(PROFILE=str(path), CREATE_ASSET="true", **{k: "" for k in POLICY_KEYS})
    )
    assert "add_note" in errors
    if operations:
        assert p.operations == ("create_asset",)
    else:
        assert p is None and "create_asset" in errors


def test_selected_missing_profile_has_no_fallback(tmp_path):
    from kix_mcp_server.dialog_config import POLICY_KEYS, parse_writer

    p, errors, _ = parse_writer(
        values(PROFILE=str(tmp_path / "missing"), **{k: "" for k in POLICY_KEYS})
    )
    assert p is None and errors


def _operator_file(tmp_path, **changes):
    data = policy() | changes
    path = tmp_path / "operator.json"
    path.write_text(json.dumps(data))
    path.chmod(0o600)
    return path


BLANK = dict.fromkeys(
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


def test_causes_that_disable_everything_are_named_without_values(tmp_path):
    from kix_mcp_server import dialog_config as d

    form = values(**BLANK, SET_STATE="true", PROFILE=str(_operator_file(tmp_path)))
    profile, errors, _ = d.parse_writer(form)
    assert profile.operations == ("add_note", "set_state") and not errors

    profile, errors, _ = d.parse_writer(form | dict(QUEUE_IDS="41", TARGET_STATE_IDS="42"))
    assert profile is None and set(errors) == {"add_note", "set_state"}
    assert all(text.startswith(d.MIXED) for text in errors.values())
    assert "queue_ids, target_state_ids" in errors["add_note"]
    assert "41" not in errors["add_note"] and "42" not in errors["add_note"]

    _, errors, _ = d.parse_writer(form | dict(WRITER_PASSWORD=""))
    assert set(errors.values()) == {d.NO_PASSWORD}
    _, errors, _ = d.parse_writer(form | dict(WRITER_USERNAME="someone-else"))
    assert set(errors.values()) == {d.MISMATCH} and "someone-else" not in d.MISMATCH
    for broken in (str(tmp_path / "missing.json"), "relative.json"):
        _, errors, _ = d.parse_writer(form | dict(PROFILE=broken))
        assert set(errors.values()) == {d.UNREADABLE}
    assert str(tmp_path) not in "".join((d.MIXED, d.MISMATCH, d.UNREADABLE, d.NO_PASSWORD))


def test_operation_missing_in_the_profile_file_is_named(tmp_path):
    from kix_mcp_server import dialog_config as d

    path = _operator_file(tmp_path, operations=["add_note"])
    profile, errors, _ = d.parse_writer(values(**BLANK, SET_STATE="true", PROFILE=str(path)))
    assert profile.operations == ("add_note",)
    assert errors == {"set_state": d.NOT_IN_PROFILE}


async def test_writer_info_names_the_policy_source(monkeypatch, tmp_path):
    from fastmcp import Client
    from test_desktop_combined import host

    from kix_mcp_server import desktop_combined

    async def source():
        async with Client(desktop_combined.bootstrap()) as client:
            return (await client.call_tool("kix_writer_info", {})).structured_content[
                "policy_source"
            ]

    host(monkeypatch, tmp_path)
    assert await source() == "dialog"
