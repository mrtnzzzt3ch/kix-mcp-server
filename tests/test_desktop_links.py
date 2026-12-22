"""Links in the desktop package: dialog policy, independent helper approval and execution."""

import json

import pytest
from fastmcp import Client
from test_desktop_combined import host
from test_dialog_config import values
from test_link_writes import args, call, writes
from test_link_writes import kix as kix_fixture
from test_workbench_review import tty
from test_workbench_storage import configured, policy

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.dialog_config import parse_writer
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.workbench_review import run_review

kix = kix_fixture

TYPES = "ConfigItem-ConfigItem:DependsOn; Ticket-ConfigItem:Normal,RelevantTo"
LINK = dict(
    source_object="ConfigItem",
    source_id=1,
    target_object="ConfigItem",
    target_id=2,
    link_type="DependsOn",
)
ON = dict(ADD_NOTE="false", CREATE_LINK="true", REMOVE_LINK="true", LINK_TYPES=TYPES)


def test_form_builds_a_link_policy():
    profile, errors, _ = parse_writer(values(**ON))
    assert not errors
    assert profile.operations == ("create_link", "remove_link")
    assert profile.link.link_types == {
        "ConfigItem-ConfigItem": ("DependsOn",),
        "Ticket-ConfigItem": ("Normal", "RelevantTo"),
    }


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "ConfigItem-ConfigItem",
        "Ticket-Ticket:Normal",
        "ConfigItem-ConfigItem:",
        "ConfigItem-ConfigItem:A; ConfigItem-ConfigItem:B",
        "ConfigItem-ConfigItem:A,A",
    ],
)
def test_bad_link_types_disable_only_the_link_operations(raw):
    profile, errors, _ = parse_writer(values(CREATE_LINK="true", LINK_TYPES=raw))
    assert profile.operations == ("add_note",)
    assert set(errors) == {"create_link"}


def test_profiles_without_links_keep_their_stored_form_and_digest():
    assert "link" not in WorkbenchProfile.model_validate_json(json.dumps(policy())).model_dump()


def test_link_operation_needs_a_policy():
    data = policy()
    data["operations"] = ["create_link"]
    with pytest.raises(ValueError, match="link"):
        WorkbenchProfile.model_validate_json(json.dumps(data))


def test_cmdb_policy_does_not_touch_link_operations():
    from kix_mcp_server.models.workbench import AssetPolicy

    asset = AssetPolicy(
        fields={"4": ("General.Vendor",)}, deployment_state_ids=(1,), incident_state_ids=(2,)
    )
    profile, errors, _ = parse_writer(values(**ON), cmdb_asset=asset)
    assert not errors and profile.operations == ("create_link", "remove_link")


async def test_package_prepares_helper_approves_and_link_is_written(
    monkeypatch, tmp_path, kix, capsys
):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, **ON)
    server = bootstrap()
    async with Client(server) as client:
        names = {t.name for t in await client.list_tools()}
        assert {"kix_list_asset_relations", "kix_prepare_link", "kix_create_link"} <= names
        info = (await client.call_tool("kix_writer_info", {})).structured_content
        assert info["enabled_operations"] == ["create_link", "remove_link"]
        plan = await call(client, "kix_prepare_link", LINK)
        refused = await call(client, "kix_create_link", args(plan), error=True)
        assert refused.is_error and not writes(kix)
        folder = tmp_path / "workbench/writes/links"
        assert (folder / f"{plan['plan_id']}.json").exists()
        tty(monkeypatch, ["2", "ja"])
        assert run_review([]) == 0
        assert not writes(kix)
        output = capsys.readouterr().out
        assert "create_link" in output and "DependsOn" in output
        assert "synthetic-writer" not in output
        receipt = await call(client, "kix_create_link", args(plan))
        removal = await call(client, "kix_prepare_link_removal", {"link_id": receipt["link_id"]})
        second = await call(
            client,
            "kix_prepare_link",
            dict(LINK, source_id=2, target_id=1, link_type="DependsOn"),
            error=True,
        )
        assert "already exists" in second.content[0].text
        # Two open proposals: the short list names IDs only, never object names.
        other = await call(
            client,
            "kix_prepare_link",
            dict(LINK, source_object="Ticket", source_id=5, target_id=1, link_type="Normal"),
        )
        tty(monkeypatch, ["2", removal["plan_id"], "ja"])
        assert run_review([]) == 0
        short = capsys.readouterr().out
        assert "ConfigItem 1 -> ConfigItem 2" in short and other["plan_id"][:8] in short
        await call(client, "kix_remove_link", args(removal))
    assert len(writes(kix)) == 2


async def test_link_operation_not_ticked_stays_disabled(monkeypatch, tmp_path, kix):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, **(ON | dict(REMOVE_LINK="false")))
    async with Client(bootstrap()) as client:
        r = await call(client, "kix_prepare_link_removal", {"link_id": 3}, error=True)
        assert r.is_error and "disabled" in r.content[0].text


def test_link_settings_stay_off_in_a_profile_without_links(tmp_path, monkeypatch):
    from kix_mcp_server.writes import link_store

    configured(tmp_path, monkeypatch)
    with pytest.raises(KixError, match="disabled"):
        link_store.settings("create_link")


def test_offline_approval_policy_refuses_unlisted_type(tmp_path, monkeypatch):
    from kix_mcp_server.workbench_config import policy_settings

    data = policy()
    data["operations"] = ["create_link"]
    data["link"] = {"link_types": {"ConfigItem-ConfigItem": ["DependsOn"]}}
    configured(tmp_path, monkeypatch, data=data)
    settings = policy_settings("create_link")
    settings.require_type("ConfigItem", "ConfigItem", "DependsOn")
    with pytest.raises(KixError, match="allowlist"):
        settings.require_type("Ticket", "ConfigItem", "DependsOn")


def test_operator_profile_supplies_the_link_types(tmp_path):
    data = policy()
    data.update(operations=["create_link"], ticket={}, asset={})
    data["link"] = {"link_types": {"ConfigItem-ConfigItem": ["DependsOn"]}}
    path = tmp_path / "operator.json"
    path.write_text(json.dumps(data))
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
    fields = blank | dict(ADD_NOTE="false", CREATE_LINK="true", PROFILE=str(path))
    profile, errors, source = parse_writer(values(**fields))
    assert not errors and source == path
    assert profile.link.link_types == {"ConfigItem-ConfigItem": ("DependsOn",)}
