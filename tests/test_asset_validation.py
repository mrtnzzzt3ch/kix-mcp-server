"""Nonpersisting aggregate checks reuse the guarded writer's exact supported-value rules."""

import json

import pytest
from fastmcp import Client
from test_asset_writes import CREATE, UPDATE
from test_asset_writes import asset_write as asset_write_fixture

from kix_mcp_server.server import create_server

asset_write = asset_write_fixture


async def test_validation_reports_all_missing_values_without_plans(asset_write):
    async with Client(create_server()) as client:
        report = (await client.call_tool("kix_validate_asset", dict(class_id=4))).structured_content
    assert not report["ready_for_prepare"] and report["checked"]
    assert {"@name", "@deployment_state_id", "@incident_state_id", "Warranty.FirstUsage"} <= {
        i["path"] for i in report["issues"]
    }
    assert not asset_write["post_count"]
    from kix_mcp_server.writes import asset_store

    assert not list(asset_store.directory().glob("*.json"))


@pytest.mark.parametrize(
    "tool,args", [("kix_validate_asset", CREATE), ("kix_validate_asset_update", UPDATE)]
)
async def test_valid_draft_through_mcp(asset_write, tool, args):
    async with Client(create_server()) as client:
        report = (await client.call_tool(tool, args)).structured_content
    assert report["ready_for_prepare"] and report["issues"] == []
    assert not asset_write["post_count"]
    assert "hidden-value" not in json.dumps(report)


async def test_multiple_field_errors_and_status_policy(asset_write):
    args = CREATE | dict(
        name=" ",
        deployment_state_id=999,
        incident_state_id=999,
        attributes={
            "General.Vendor": "\x1bprivate",
            "Warranty.FirstUsage": "yesterday",
            "General.Secret": "private",
        },
    )
    async with Client(create_server()) as client:
        report = (await client.call_tool("kix_validate_asset", args)).structured_content
    assert len(report["issues"]) >= 5 and not report["ready_for_prepare"]
    assert "private" not in json.dumps(report)


async def test_noop_update_is_explicit(asset_write):
    async with Client(create_server()) as client:
        report = (
            await client.call_tool(
                "kix_validate_asset_update",
                dict(asset_id=1, attributes={"General.Vendor": "Synthetic Inc"}),
            )
        ).structured_content
    assert not report["ready_for_prepare"] and "General.Vendor" in report["unchanged"]
    assert any(i["code"] == "no_change" for i in report["issues"])


async def test_disabled_operation_is_policy_report_before_auth(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("KIX_WRITE_ENABLED", "false")
    async with Client(create_server()) as client:
        report = (await client.call_tool("kix_validate_asset", {})).structured_content
    assert not report["checked"] and not report["ready_for_prepare"]
    assert report["issues"][0]["code"] == "policy_blocked"


async def test_missing_class_is_report_without_network(asset_write):
    async with Client(create_server()) as client:
        report = (await client.call_tool("kix_validate_asset", {})).structured_content
    assert not report["checked"] and report["issues"][0]["path"] == "@class_id"


@pytest.mark.parametrize("change", ["complex", "drift"])
async def test_unsafe_existing_data_is_blocked(asset_write, change):
    if change == "complex":
        asset_write["data"]["General"]["Attachment"] = ["private"]
    else:
        asset_write["version_definition_id"] = 999
    async with Client(create_server()) as client:
        report = (await client.call_tool("kix_validate_asset_update", UPDATE)).structured_content
    assert not report["ready_for_prepare"] and not report["checked"]
    assert "private" not in json.dumps(report)


async def test_unknown_class_policy_is_explicit(asset_write):
    async with Client(create_server()) as client:
        report = (
            await client.call_tool("kix_validate_asset", CREATE | dict(class_id=99))
        ).structured_content
    assert report["issues"][0]["code"] == "policy_blocked" and not report["checked"]


@pytest.mark.parametrize("kind", ["missing_time", "class_policy", "invalid_config"])
async def test_validation_preconditions_are_not_success(asset_write, monkeypatch, kind):
    if kind == "missing_time":
        asset_write["asset"].pop("ChangeTime")
    elif kind == "class_policy":
        monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", '{"5":["General.Vendor"]}')
    else:
        monkeypatch.setenv("KIX_WRITE_PASSWORD", "")
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_validate_asset_update", UPDATE, raise_on_error=False)
    if kind == "invalid_config":
        assert result.is_error
    else:
        assert not result.structured_content["checked"]
        assert not result.structured_content["ready_for_prepare"]


async def test_changed_root_is_not_listed_as_unchanged(asset_write):
    async with Client(create_server()) as client:
        report = (
            await client.call_tool("kix_validate_asset_update", dict(asset_id=1, name="Changed"))
        ).structured_content
    assert report["ready_for_prepare"] and "@name" not in report["unchanged"]


async def test_noop_empty_attribute_uses_preservation_semantics(asset_write):
    async with Client(create_server()) as client:
        report = (
            await client.call_tool(
                "kix_validate_asset_update", dict(asset_id=1, attributes={"General.Model": ""})
            )
        ).structured_content
    # Nonempty old model is an intentional clear, not a missing value.
    assert report["ready_for_prepare"] and "General.Model" not in report["unchanged"]


def test_aggregate_field_limits_policy_and_unsupported_required():
    import copy

    from test_asset_details import DEFINITION

    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.models.asset_schema import build_data, parse_schema
    from kix_mcp_server.models.asset_validation import assess_version

    raw = dict(ClassID=4, DefinitionID=19, Version=1, Definition=copy.deepcopy(DEFINITION))
    schema = parse_schema(raw, 4)
    kwargs = dict(
        old={}, attributes={}, name="Synthetic", deployment_state_id=16, incident_state_id=1
    )
    issues, _ = assess_version(schema, ("unknown",), **kwargs)
    assert issues[0].code == "policy_blocked"
    issues, _ = assess_version(
        schema, ("General.Vendor",), **(kwargs | {"attributes": {str(i): "x" for i in range(21)}})
    )
    assert any(i.code == "limit_exceeded" for i in issues)
    issues, _ = assess_version(
        schema,
        ("General.Vendor",),
        **(kwargs | {"attributes": {"General.Attachment": "private", "x" * 300: "private"}}),
    )
    assert any(i.code == "unsupported_field" for i in issues)
    assert len(issues[1].path) <= 260
    with pytest.raises(KixError):
        build_data({}, schema)
    raw["Definition"][0]["Sub"][-1].update(CountMin=1)
    raw["Definition"][0]["Sub"][-1]["Input"]["Required"] = 1
    issues, _ = assess_version(parse_schema(raw, 4), ("General.Vendor",), **kwargs)
    assert any(i.code == "unsupported_field" for i in issues)


def test_aggregate_nonpositive_status_and_private_payload_name_validation():
    from pydantic import ValidationError

    from kix_mcp_server.models.asset_schema import parse_schema
    from kix_mcp_server.models.asset_validation import assess_version
    from kix_mcp_server.models.asset_writes import AssetVersionPayload

    schema = parse_schema(
        dict(
            ClassID=4,
            DefinitionID=19,
            Version=1,
            Definition=[dict(Key="A", Input={"Type": "Text"})],
        ),
        4,
    )
    issues, _ = assess_version(
        schema,
        ("A",),
        old={},
        attributes={},
        name="x",
        deployment_state_id=0,
        incident_state_id=True,
    )
    assert len(issues) == 2
    with pytest.raises(ValidationError):
        AssetVersionPayload(Name=" ", DeplStateID=1, InciStateID=1, Data={})


async def test_transport_failure_aborts_validation(asset_write, monkeypatch):
    from kix_mcp_server.api.errors import KixError

    class Broken:
        async def __aenter__(self):
            raise KixError("Controlled transport failure.")

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(
        "kix_mcp_server.writes.asset_ops.AssetDetailClient", lambda config: Broken()
    )
    async with Client(create_server()) as client:
        result = await client.call_tool("kix_validate_asset", CREATE, raise_on_error=False)
    assert result.is_error and not result.structured_content


@pytest.mark.parametrize("kind", ["missing_password", "profile_target", "workspace_identity"])
async def test_workbench_configuration_integrity_errors_are_tool_errors(
    tmp_path, monkeypatch, kind
):
    from test_workbench_storage import configured, policy

    from kix_mcp_server.workbench_config import current_binding

    root, path = configured(
        tmp_path, monkeypatch, password=None if kind == "missing_password" else "synthetic"
    )
    current_binding("create_asset")
    if kind == "profile_target":
        path.write_text(json.dumps(policy() | {"writer_login": "other"}))
    elif kind == "workspace_identity":
        identity = root / "workspace.json"
        data = json.loads(identity.read_text())
        data["workspace_id"] = "b" * 32
        identity.write_text(json.dumps(data))
    async with Client(create_server(modules=("asset_create",))) as client:
        result = await client.call_tool(
            "kix_validate_asset", dict(class_id=4), raise_on_error=False
        )
    assert result.is_error
