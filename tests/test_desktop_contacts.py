"""D2b in workbench and desktop package: contact write policy, helper approval, execution."""

import json

import pytest
from pydantic import ValidationError
from test_asset_contact_flow import POLICY, owner
from test_asset_contact_flow import contacts as contacts_fixture
from test_asset_details import FIELDS
from test_asset_writes import asset_write as asset_write_fixture
from test_desktop_combined import host
from test_dialog_config import values
from test_workbench_review import tty
from test_workbench_storage import configured, policy

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.dialog_config import parse_writer
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.workbench_review import run_review

asset_write = asset_write_fixture
contacts = contacts_fixture

ASSET = dict(
    ADD_NOTE="false",
    UPDATE_ASSET="true",
    ASSET_FIELDS="4:General.Vendor,General.Owner",
    DEPLOYMENT_STATE_IDS="16",
    INCIDENT_STATE_IDS="1",
)
ON = ASSET | dict(ASSET_CONTACT_FIELDS=json.dumps(POLICY))


def contact_profile():
    data = policy()
    data["asset"]["fields"] = {"4": [*FIELDS, "General.Owner"]}
    data["asset"]["contact_fields"] = POLICY
    return data


def test_form_builds_a_contact_policy():
    profile, errors, _ = parse_writer(values(**ON))
    assert not errors and profile.operations == ("update_asset",)
    assert profile.asset.contact_fields["4"]["General.Owner"].contact_ids == [5, 6]


@pytest.mark.parametrize(
    "raw",
    [
        "{not-json",
        "[]",
        '{"4":{"General.Other":{"contact_ids":[5]}}}',
        '{"5":{"General.Owner":{"contact_ids":[5]}}}',
        '{"4":{"General.Owner":{"contact_ids":[]}}}',
        '{"4":{"General.Owner":{"contact_ids":[5,5]}}}',
        '{"4":{"General.Owner":{"contact_ids":[0]}}}',
        '{"4":{"General.Owner":{"contact_ids":[5],"names":["x"]}}}',
    ],
)
def test_bad_contact_policy_disables_only_the_asset_operation(raw):
    profile, errors, _ = parse_writer(
        values(**(ON | dict(ADD_NOTE="true", ASSET_CONTACT_FIELDS=raw)))
    )
    assert profile.operations == ("add_note",)
    assert set(errors) == {"update_asset"}
    assert raw not in json.dumps(errors)


def test_empty_form_field_means_no_contact_writes():
    profile, errors, _ = parse_writer(values(**(ASSET | dict(ASSET_CONTACT_FIELDS=""))))
    assert not errors and profile.asset.contact_fields == {}


def test_profiles_without_contacts_keep_their_stored_form_and_digest():
    stored = WorkbenchProfile.model_validate_json(json.dumps(policy())).model_dump()
    assert "contact_fields" not in stored["asset"]


def test_cmdb_snapshot_cannot_carry_a_contact_policy():
    data = contact_profile() | {"cmdb_profile_path": "/private/profile.json"}
    with pytest.raises(ValidationError, match="contact"):
        WorkbenchProfile.model_validate_json(json.dumps(data))


def test_operator_profile_with_contacts_conflicts_with_cmdb_policy(tmp_path):
    from kix_mcp_server.models.workbench import AssetPolicy

    data = contact_profile()
    data["operations"] = ["add_note"]
    path = tmp_path / "operator.json"
    path.write_text(json.dumps(data))
    path.chmod(0o600)
    asset = AssetPolicy(
        fields={"4": ("General.Vendor",)}, deployment_state_ids=(1,), incident_state_ids=(2,)
    )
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
    profile, errors, _ = parse_writer(values(**blank, PROFILE=str(path)), cmdb_asset=asset)
    assert profile is None and set(errors) == {"add_note"}


def test_operator_profile_supplies_the_contact_policy(tmp_path):
    path = tmp_path / "operator.json"
    path.write_text(json.dumps(contact_profile()))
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
    fields = blank | dict(ADD_NOTE="false", UPDATE_ASSET="true", PROFILE=str(path))
    profile, errors, source = parse_writer(values(**fields))
    assert not errors and source == path
    assert profile.asset.contact_fields["4"]["General.Owner"].contact_ids == [5, 6]
    mixed, errors, _ = parse_writer(
        values(**(fields | dict(ASSET_CONTACT_FIELDS=json.dumps(POLICY))))
    )
    assert mixed is None and errors


async def test_package_dialog_binds_the_writer_contact_policy(monkeypatch, tmp_path):
    from kix_mcp_server.asset_config import AssetContactPolicy, AssetWriteSettings
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, **ON)
    bootstrap()
    assert AssetWriteSettings().asset_contact_fields["4"]["General.Owner"].contact_ids == [5, 6]
    # The writer allowlist grants no reader-side contact reference output (D2a stays separate).
    assert AssetContactPolicy().contact_fields == {}
    text = (tmp_path / "workbench/dialog-profiles/lab.json").read_text()
    assert json.loads(text)["asset"]["contact_fields"] == POLICY


def test_package_dialog_rejects_contacts_next_to_a_cmdb_profile(monkeypatch, tmp_path):
    from kix_mcp_server.context import ContextConfigurationError
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, CMDB_PROFILE="/never/read.json", **ON)
    with pytest.raises(ContextConfigurationError, match="one CMDB policy source"):
        bootstrap()


async def test_workbench_prepares_helper_approves_and_contact_is_written(
    contacts, tmp_path, monkeypatch, capsys
):
    from kix_mcp_server.writes import asset_ops

    configured(tmp_path, monkeypatch, data=contact_profile())
    preview = await asset_ops.prepare_update(asset_id=1, attributes=owner(6))
    assert preview["contact_changes"]["General.Owner"]["after"] == [
        {"contact_id": 6, "valid_id": 1, "status": "available"}
    ]
    # No approval file yet: the tool layer reports this as a missing local approval.
    with pytest.raises(FileNotFoundError):
        await asset_ops.execute_asset(preview["plan_id"], preview["sha256"], "update_asset")
    before = len(contacts["requests"])
    tty(monkeypatch, ["", "ja"])
    assert run_review([]) == 0
    assert len(contacts["requests"]) == before and contacts["post_count"] == 0
    shown = capsys.readouterr().out
    assert "contact_guard" in shown and "synthetic" not in shown.replace("Synthetic", "")
    await asset_ops.execute_asset(preview["plan_id"], preview["sha256"], "update_asset")
    posted = contacts["post_payload"]["ConfigItemVersion"]["Data"]["General"]
    assert posted["Owner"] == 6 and contacts["post_count"] == 1


async def test_workbench_refuses_contacts_outside_the_profile(contacts, tmp_path, monkeypatch):
    from kix_mcp_server.writes import asset_ops

    configured(tmp_path, monkeypatch, data=contact_profile())
    with pytest.raises(KixError, match="not approved"):
        await asset_ops.prepare_update(asset_id=1, attributes=owner(7))
    assert contacts["post_count"] == 0


async def test_workbench_without_contact_policy_keeps_contacts_unsupported(
    contacts, tmp_path, monkeypatch
):
    from kix_mcp_server.writes import asset_ops

    data = contact_profile()
    del data["asset"]["contact_fields"]
    configured(tmp_path, monkeypatch, data=data)
    with pytest.raises(KixError):
        await asset_ops.prepare_update(asset_id=1, attributes=owner(6))
    assert contacts["post_count"] == 0


def test_workbench_contact_path_must_also_be_a_write_field():
    data = contact_profile()
    data["asset"]["fields"] = {"4": FIELDS}
    with pytest.raises(ValidationError, match="Contact"):
        WorkbenchProfile.model_validate_json(json.dumps(data))
