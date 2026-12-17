import json

import pytest

from kix_mcp_server.asset_config import AssetIdentityPolicy, AssetPolicy, AssetWriteSettings
from kix_mcp_server.context import ContextConfigurationError

URL = "https://kix.example.invalid/api/v1"


@pytest.fixture
def profile(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "profile.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "base_url": URL,
                "discovery": True,
                "classes": {
                    "4": {
                        "schema": True,
                        "fields": {
                            "General.Read": {"read": True},
                            "General.Identity": {"identify": True},
                            "General.Write": {"write": True},
                            "General.Choice": {
                                "read": True,
                                "write": True,
                                "catalog": "Example::Choice",
                                "list_choices": True,
                                "item_ids": [2],
                            },
                        },
                    }
                },
                "deployment_state_ids": [3],
                "incident_state_ids": [4],
            }
        )
    )
    path.chmod(0o600)
    monkeypatch.setenv("KIX_CMDB_PROFILE", str(path))
    for prefix in ("KIX_", "KIX_WRITE_"):
        monkeypatch.setenv(prefix + "BASE_URL", URL)
        monkeypatch.setenv(prefix + "USERNAME", "example-agent")
        monkeypatch.setenv(prefix + "PASSWORD", "example-password")
    return path


def test_native_profile_keeps_permission_projections_separate(profile):
    assert AssetPolicy().paths(4) == ("General.Read", "General.Choice")
    assert AssetIdentityPolicy().paths(4) == ("General.Identity",)
    write = AssetWriteSettings()
    assert write.paths(4) == ("General.Write", "General.Choice")
    assert write.asset_choice_fields["4"]["General.Choice"].item_ids == [2]
    assert write.asset_deployment_state_ids == (3,)


def test_native_profile_fails_closed_for_wrong_target(profile, monkeypatch):
    monkeypatch.setenv("KIX_WRITE_BASE_URL", "https://other.example.invalid/api/v1")
    with pytest.raises(ContextConfigurationError):
        AssetWriteSettings()


def test_native_profile_does_not_union_with_old_allowlists(profile, monkeypatch):
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["General.Legacy"]}')
    assert "General.Legacy" not in AssetPolicy().paths(4)


def test_check_profile_suppresses_private_values(profile, capsys):
    from kix_mcp_server.cmdb_intake import main

    assert main(["check-profile", str(profile)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["valid"] and report["class_count"] == 1
    assert "General.Read" not in str(report)
    profile.write_text('{"schema_version":1,"password":"secret-value"}')
    assert main(["check-profile", str(profile)]) == 2
    assert "secret-value" not in str(capsys.readouterr())


@pytest.mark.parametrize(
    "mutate",
    [
        lambda data: data.replace('{"read": true}', "{}"),
        lambda data: data.replace('{"read": true}', '{"list_choices": true}'),
        lambda data: data.replace('"list_choices": true', '"list_choices": false'),
        lambda data: data.replace('"base_url":', '"schema_version": 1, "base_url":'),
        lambda data: data.replace('"write": true', '"write": "true"'),
        lambda data: data.replace('"item_ids": [2]', '"item_ids": []'),
        lambda data: data.replace('"General.Write"', '"../secret"'),
        lambda data: data.replace('"deployment_state_ids": [3]', '"deployment_state_ids": [3, 3]'),
    ],
)
def test_invalid_profile_blocks_legacy_fallback(profile, monkeypatch, mutate):
    profile.write_text(mutate(profile.read_text()))
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["General.Legacy"]}')
    with pytest.raises(ContextConfigurationError):
        AssetPolicy()


def test_profile_file_must_be_private_and_absolute(profile, monkeypatch):
    profile.chmod(0o644)
    with pytest.raises(ContextConfigurationError):
        AssetPolicy()
    monkeypatch.setenv("KIX_CMDB_PROFILE", profile.name)
    with pytest.raises(ContextConfigurationError):
        AssetPolicy()


def test_combined_desktop_uses_profile_with_independent_switches(profile, monkeypatch, tmp_path):
    from test_desktop_combined import host

    from kix_mcp_server import workbench_config
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.asset_config import AssetWriteSwitch
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, CMDB_PROFILE=str(profile), BASE_URL=URL, CREATE_ASSET="true")
    bootstrap()
    assert AssetPolicy().paths(4) == ("General.Read", "General.Choice")
    assert AssetWriteSettings().paths(4) == ("General.Write", "General.Choice")
    assert AssetWriteSwitch().asset_create_enabled
    assert not AssetWriteSwitch().asset_update_enabled
    assert workbench_config.get_profile().operations == ("add_note", "create_asset")
    original = profile.read_text()
    profile.write_text(original.replace("General.Write", "General.Other"))
    with pytest.raises(KixError, match="profile changed"):
        workbench_config.require_operation("create_asset")
    assert workbench_config.require_operation("add_note").ticket.note_channel_id == 1
    profile.unlink()
    with pytest.raises(KixError, match="unavailable"):
        workbench_config.require_operation("create_asset")


def test_combined_desktop_rejects_mixed_legacy_policy(profile, monkeypatch, tmp_path):
    from test_desktop_combined import host

    from kix_mcp_server.desktop_combined import bootstrap

    host(
        monkeypatch,
        tmp_path,
        CMDB_PROFILE=str(profile),
        BASE_URL=URL,
        ASSET_READER_FIELDS='{"4":["General.Legacy"]}',
    )
    with pytest.raises(ContextConfigurationError):
        bootstrap()


def test_read_only_catalog_never_grants_write(profile):
    from kix_mcp_server.asset_config import AssetChoicePolicy

    profile.write_text(
        profile.read_text().replace(
            '"write": true, "catalog": "Example::Choice", "list_choices": true, "item_ids": [2]',
            '"catalog": "Example::Choice", "list_choices": true',
        )
    )
    assert AssetChoicePolicy().catalog(4, "General.Choice") == "Example::Choice"
    assert AssetWriteSettings().paths(4) == ("General.Write",)


def test_native_reader_configuration_failure_is_redacted(profile, monkeypatch):
    monkeypatch.setenv("KIX_BASE_URL", "malformed-private-value")
    with pytest.raises(ContextConfigurationError, match="Invalid local CMDB profile"):
        AssetPolicy()


def test_desktop_target_must_be_https_before_binding(profile, monkeypatch, tmp_path):
    from test_desktop_combined import host

    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, CMDB_PROFILE=str(profile), BASE_URL="http://example.invalid/api/v1")
    with pytest.raises(ContextConfigurationError, match="Invalid connection target"):
        bootstrap()


async def test_schema_refuses_a_connection_switched_after_policy_read(profile, monkeypatch):
    from fastmcp.exceptions import ToolError

    from kix_mcp_server.config import KixSettings
    from kix_mcp_server.tools import asset_details

    def switched_connection():
        return KixSettings(base_url="https://other.example.invalid/api/v1")

    monkeypatch.setattr(asset_details, "load_kix_settings", switched_connection)
    with pytest.raises(ToolError, match="target"):
        await asset_details.kix_get_asset_schema(4)


@pytest.mark.parametrize("old_input", ["{malformed-json", '{"4":["General.Legacy"]}'])
def test_profile_replaces_legacy_native_inputs_entirely(profile, monkeypatch, old_input):
    monkeypatch.setenv("KIX_ASSET_FIELDS", old_input)
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", old_input)
    assert AssetPolicy().paths(4) == ("General.Read", "General.Choice")
    assert AssetWriteSettings().paths(4) == ("General.Write", "General.Choice")


def test_boolean_is_not_a_schema_version(profile):
    profile.write_text(profile.read_text().replace('"schema_version": 1', '"schema_version": true'))
    with pytest.raises(ContextConfigurationError):
        AssetPolicy()


def test_desktop_checks_profile_drift_for_reader_and_local_writer(profile, monkeypatch, tmp_path):
    from test_desktop_combined import host

    from kix_mcp_server import workbench_config
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, CMDB_PROFILE=str(profile), BASE_URL=URL, CREATE_ASSET="true")
    bootstrap()
    saved = workbench_config.get_profile()
    original = profile.read_text()
    profile.write_text(original.replace("General.Read", "General.Other"))
    with pytest.raises(ContextConfigurationError):
        AssetPolicy()
    # Read-policy change leaves the independent writer projection valid.
    assert workbench_config.policy_settings("create_asset").paths(4)[0] == "General.Write"
    profile.write_text(original.replace("General.Write", "General.Other"))
    # Independent helper loads its persisted snapshot rather than the live server object.
    monkeypatch.setattr("kix_mcp_server.context._desktop_context", None)
    from kix_mcp_server.context import get_context

    get_context.cache_clear()
    monkeypatch.setattr(workbench_config, "_active", None)
    workbench_config.activate(
        saved.context_id,
        tmp_path / "workbench/dialog-profiles/lab.json",
        root=tmp_path / "workbench",
        dialog_profile=True,
    )
    with pytest.raises(KixError, match="profile changed"):
        workbench_config.policy_settings("create_asset")
    assert workbench_config.policy_settings("add_note").note_channel_id == 1


@pytest.mark.parametrize("overlap", [False, True])
def test_desktop_can_reuse_ticket_only_operator_profile(profile, monkeypatch, tmp_path, overlap):
    from test_desktop_combined import host
    from test_dialog_config import values

    from kix_mcp_server import workbench_config
    from kix_mcp_server.desktop_combined import bootstrap
    from kix_mcp_server.dialog_config import POLICY_KEYS, parse_writer

    starting, _, _ = parse_writer(values(BASE_URL=URL))
    starting = starting.model_dump(mode="json")
    if overlap:
        starting["asset"]["fields"] = {"4": ["General.Old"]}
    existing = tmp_path / "existing.json"
    existing.write_text(json.dumps(starting))
    existing.chmod(0o600)
    host(
        monkeypatch,
        tmp_path,
        **(
            {
                "CMDB_PROFILE": str(profile),
                "BASE_URL": URL,
                "CREATE_ASSET": "true",
                "PROFILE": str(existing),
            }
            | dict.fromkeys(POLICY_KEYS, "")
        ),
    )
    bootstrap()
    if overlap:
        assert workbench_config._active is None
        assert AssetPolicy().paths(4)[0] == "General.Read"
    else:
        assert workbench_config.get_profile().operations == ("add_note", "create_asset")
        assert workbench_config.policy_settings("create_asset").paths(4)[0] == "General.Write"


def test_workbench_snapshot_rejects_relative_profile_path():
    from pydantic import ValidationError
    from test_dialog_config import values

    from kix_mcp_server.dialog_config import parse_writer
    from kix_mcp_server.models.workbench import WorkbenchProfile

    profile, _, _ = parse_writer(values())
    data = profile.model_dump(mode="json") | {"cmdb_profile_path": "relative.json"}
    with pytest.raises(ValidationError, match="must be absolute"):
        WorkbenchProfile.model_validate_json(json.dumps(data))


def test_cmdb_profile_has_no_contact_reference_projection(profile, monkeypatch):
    from kix_mcp_server.asset_config import AssetContactPolicy

    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", '{"4":["General.Owner"]}')
    assert AssetContactPolicy().contact_fields == {}
