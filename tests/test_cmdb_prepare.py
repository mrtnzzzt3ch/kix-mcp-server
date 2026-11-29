"""Bridge reviewed read deltas into existing locally approved asset plans, mocks only."""

import asyncio
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError
from test_asset_details import DATA
from test_asset_writes import asset_write as asset_write
from test_cmdb_intake import manifest

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.cmdb_files import private_json_bytes
from kix_mcp_server.cmdb_intake import IntakeError, main
from kix_mcp_server.cmdb_prepare import prepare_from_manifest
from kix_mcp_server.cmdb_reconcile import compare_manifest
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.asset_writes import AssetProposal, StoredAssetPlan
from kix_mcp_server.seed.journal import read_private, save_journal
from kix_mcp_server.writes import asset_ops, asset_store


def legacy_wire():
    return dict(
        operation="update_asset",
        plan_id="a" * 32,
        target_url="https://example.invalid/api/v1",
        writer_login="writer",
        expires_at=2000000000,
        class_id=4,
        definition_id=19,
        schema_hash="b" * 64,
        allowed_fields=["General.Model"],
        asset_id=1,
        before_state={"asset_id": 1},
        before_data_hash="c" * 64,
        payload=dict(
            Name="Synthetic", DeplStateID=16, InciStateID=1, Data=dict(General=dict(Model="new"))
        ),
        changes={"General.Model": dict(before="old", after="new")},
    )


def test_legacy_digest_is_frozen_before_intake_field_existed():
    proposal = AssetProposal.model_validate_json(json.dumps(legacy_wire()))
    assert "intake" not in proposal.model_dump(mode="json")
    assert (
        fingerprint(proposal.model_dump(mode="json"))
        == "b5367019682be373a01a18de4bba176ea3808e0000d065e574ff62b2f45b62be"
    )
    assert (
        "intake" not in json.loads(StoredAssetPlan(proposal=proposal).model_dump_json())["proposal"]
    )


@pytest.fixture
def bridge(asset_write, monkeypatch):
    # Reader and writer see the same synthetic backend, but use separate configuration.
    monkeypatch.setattr(
        "kix_mcp_server.cmdb_reconcile.AssetDetailClient", asset_ops.AssetDetailClient
    )
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1",
        USERNAME="reader",
        PASSWORD="synthetic",
        ASSET_FIELDS=json.dumps({"4": ["General.Model"]}),
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    return asset_write


async def inputs(*, value="PRIVATE-new", run_status="complete"):
    doc = manifest()
    doc["facts"][0]["value"] = value
    if value is None:
        doc["facts"][0]["evidence"] = {"kind": "O"}
    doc["source"]["run_status"] = run_status
    raw = json.dumps(doc).encode()
    binding = dict(
        binding_version=1,
        manifest_sha256=hashlib.sha256(raw).hexdigest(),
        subject=doc["subject"],
        target_url="https://example.invalid/api/v1",
        asset_id=1,
        asset_number="0001",
        class_id=4,
        fields=dict(model="General.Model"),
    )
    bound = json.dumps(binding).encode()
    report = await compare_manifest(raw, bound)
    selection = dict(
        selection_version=1,
        manifest_sha256=hashlib.sha256(raw).hexdigest(),
        binding_sha256=hashlib.sha256(bound).hexdigest(),
        comparison_sha256=hashlib.sha256(private_json_bytes(report)).hexdigest(),
        writer_login="writer",
        decisions=dict(model="replace_conflict"),
    )
    return raw, bound, json.dumps(selection).encode(), report


async def test_reviewed_bridge_plan_show_approval_execute_and_replay(bridge):
    raw, bound, selection, report = await inputs()
    result = await prepare_from_manifest(raw, bound, selection)
    assert (
        result["status"] == "prepared"
        and result["approval_required"]
        and not result["ready_for_write"]
    )
    assert "PRIVATE" not in json.dumps(result) and bridge["post_count"] == 0
    ids = {k: result[k] for k in ("plan_id", "sha256")}
    shown = asset_store.inspect_asset_plan(result["plan_id"])
    assert shown["changes"] == {"General.Model": dict(before="Model 1", after="PRIVATE-new")}
    assert shown["intake"]["manifest_sha256"] == hashlib.sha256(raw).hexdigest()
    assert shown["intake"]["selected_fields"] == {"model": "General.Model"}
    with pytest.raises((KixError, OSError), match="private|file|exist"):
        await asset_ops.execute_asset(**ids, operation="update_asset")
    assert bridge["post_count"] == 0
    asset_store.approve_asset_plan(**ids)
    receipt = await asset_ops.execute_asset(**ids, operation="update_asset")
    assert not receipt.replayed and bridge["post_count"] == 1
    assert bridge["data"]["General"]["Secret"] == DATA["General"]["Secret"]
    assert bridge["data"]["Network"] == DATA["Network"]
    count = len(bridge["requests"])
    replay = await asset_ops.execute_asset(**ids, operation="update_asset")
    assert replay.replayed and len(bridge["requests"]) == count
    with pytest.raises(IntakeError, match="comparison changed"):
        await prepare_from_manifest(raw, bound, selection)
    assert bridge["post_count"] == 1


@pytest.mark.parametrize(
    "key", ["manifest_sha256", "binding_sha256", "comparison_sha256", "writer_login"]
)
async def test_selection_binding_failures_create_no_plan(bridge, key):
    raw, bound, selection, _ = await inputs()
    review = json.loads(selection)
    review[key] = "other" if key == "writer_login" else "0" * 64
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, json.dumps(review).encode())
    assert bridge["post_count"] == 0 and not list(
        Path(".kix-mcp-writes/assets").glob("[a-f0-9]*.json")
    )


@pytest.mark.parametrize(
    "decisions",
    [{"model": "fill"}, {"purpose": "replace_conflict"}, {"operating_system": "fill"}, {}],
)
async def test_unknown_unmapped_or_wrong_conflict_decision_cannot_prepare(bridge, decisions):
    raw, bound, selection, _ = await inputs()
    review = json.loads(selection)
    review["decisions"] = decisions
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, json.dumps(review).encode())
    assert bridge["post_count"] == 0


async def test_writer_disabled_before_reader_or_writer_network(bridge, monkeypatch):
    raw, bound, selection, _ = await inputs()
    bridge["requests"].clear()
    monkeypatch.setenv("KIX_WRITE_ENABLED", "false")
    with pytest.raises(IntakeError, match="disabled locally"):
        await prepare_from_manifest(raw, bound, selection)
    assert not bridge["requests"]


@pytest.mark.parametrize("drift", ["data", "state", "target", "actor"])
async def test_reader_writer_gap_is_bound_before_persist(bridge, monkeypatch, drift):
    raw, bound, selection, _ = await inputs()
    original = asset_ops.prepare_update

    async def changed(**kwargs):
        if drift == "data":
            bridge["data"]["General"]["Secret"] = "PRIVATE-changed"
        elif drift == "state":
            bridge["asset"]["Name"] = "PRIVATE-changed"
        elif drift == "target":
            monkeypatch.setenv("KIX_WRITE_BASE_URL", "https://other.invalid/api/v1")
        else:
            monkeypatch.setenv("KIX_WRITE_USERNAME", "other")
        return await original(**kwargs)

    monkeypatch.setattr(asset_ops, "prepare_update", changed)
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, selection)
    assert bridge["post_count"] == 0 and not list(
        Path(".kix-mcp-writes/assets").glob("[a-f0-9]*.json")
    )


async def test_provenance_is_covered_by_existing_approval_digest(bridge):
    raw, bound, selection, _ = await inputs()
    result = await prepare_from_manifest(raw, bound, selection)
    ids = {k: result[k] for k in ("plan_id", "sha256")}
    asset_store.approve_asset_plan(**ids)
    path = asset_store.path_for(result["plan_id"])
    data = json.loads(read_private(path))
    data["proposal"]["intake"]["selection_sha256"] = "0" * 64
    save_journal(path, StoredAssetPlan.model_validate_json(json.dumps(data)))
    with pytest.raises(KixError, match="binding changed"):
        await asset_ops.execute_asset(**ids, operation="update_asset")
    assert bridge["post_count"] == 0


@pytest.mark.parametrize("value", ["Model 1", None, "   "])
async def test_unchanged_unknown_and_empty_values_do_not_prepare(bridge, value):
    raw, bound, selection, _ = await inputs(value=value)
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, selection)
    assert bridge["post_count"] == 0


@pytest.mark.parametrize("status", ["partial", "failed"])
async def test_incomplete_source_never_reaches_writer_or_reader(bridge, status):
    raw, bound, selection, _ = await inputs(run_status=status)
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, selection)
    assert not bridge["requests"]


async def test_hidden_unselected_payload_change_rejected_before_business_post(bridge):
    raw, bound, selection, _ = await inputs()
    plan = await prepare_from_manifest(raw, bound, selection)
    path = asset_store.path_for(plan["plan_id"])
    data = json.loads(read_private(path))
    data["proposal"]["payload"]["Data"]["General"]["Vendor"] = "PRIVATE-unselected"
    save_journal(path, StoredAssetPlan.model_validate_json(json.dumps(data)))
    # Re-inspection yields a different digest, but the intake scope remains model only.
    altered = asset_store.inspect_asset_plan(plan["plan_id"])
    ids = {k: altered[k] for k in ("plan_id", "sha256")}
    asset_store.approve_asset_plan(**ids)
    with pytest.raises(KixError, match="selected"):
        await asset_ops.execute_asset(**ids, operation="update_asset")
    assert bridge["post_count"] == 0


@pytest.mark.parametrize("kind", ["name", "deployment", "incident", "selected_payload"])
async def test_intake_model_scope_matches_displayed_selected_changes(bridge, kind):
    raw, bound, selection, _ = await inputs()
    plan = await prepare_from_manifest(raw, bound, selection)
    data = json.loads(read_private(asset_store.path_for(plan["plan_id"])))
    if kind == "selected_payload":
        data["proposal"]["payload"]["Data"]["General"]["Model"] = "different"
    else:
        key = {"name": "Name", "deployment": "DeplStateID", "incident": "InciStateID"}[kind]
        data["proposal"]["payload"][key] = "different" if kind == "name" else 99
    with pytest.raises(ValidationError):
        StoredAssetPlan.model_validate_json(json.dumps(data))


def cli_inputs(tmp_path, raw, bound, selection):
    paths = []
    for name, data in (("manifest", raw), ("binding", bound), ("selection", selection)):
        path = tmp_path / (name + ".json")
        path.write_bytes(data)
        paths.append(path)
    return [
        "prepare-update",
        str(paths[0]),
        "--binding",
        str(paths[1]),
        "--selection",
        str(paths[2]),
    ]


def test_prepare_cli_uses_existing_private_plan_store(bridge, tmp_path, capsys):
    raw, bound, selection, _ = asyncio.run(inputs())
    assert main(cli_inputs(tmp_path, raw, bound, selection)) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert (
        result["approval_required"]
        and not result["ready_for_write"]
        and "PRIVATE" not in captured.out
    )
    assert not (asset_store.DIRECTORY / (result["plan_id"] + ".approval.json")).exists()
    assert bridge["post_count"] == 0


def test_installed_prepare_cli_disabled_before_reader_configuration(bridge, tmp_path):
    raw, bound, selection, _ = asyncio.run(inputs())
    args = cli_inputs(tmp_path, raw, bound, selection)
    result = subprocess.run(
        [str(Path(sys.executable).with_name("kix-cmdb")), *args],
        capture_output=True,
        text=True,
        timeout=5,
        env=os.environ | {"KIX_WRITE_ENABLED": "false", "KIX_BASE_URL": "PRIVATE-invalid"},
    )
    assert result.returncode == 2 and "disabled locally" in result.stderr
    assert result.stdout == "" and "PRIVATE" not in result.stderr


async def test_writer_trailing_slash_is_same_api_target(bridge, monkeypatch):
    monkeypatch.setenv("KIX_WRITE_BASE_URL", "https://example.invalid/api/v1/")
    raw, bound, selection, _ = await inputs()
    result = await prepare_from_manifest(raw, bound, selection)
    assert result["status"] == "prepared" and bridge["post_count"] == 0


async def test_explicit_fill_candidate_uses_existing_update_plan(bridge):
    bridge["data"]["General"]["Model"] = ""
    raw, bound, selection, _ = await inputs()
    review = json.loads(selection)
    review["decisions"]["model"] = "fill"
    result = await prepare_from_manifest(raw, bound, json.dumps(review).encode())
    shown = asset_store.inspect_asset_plan(result["plan_id"])
    assert shown["changes"]["General.Model"]["before"] is None
    assert bridge["post_count"] == 0


async def test_writer_field_revocation_before_reader(bridge, monkeypatch):
    raw, bound, selection, _ = await inputs()
    bridge["requests"].clear()
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": ["General.Vendor"]}))
    with pytest.raises(IntakeError, match="allowlist"):
        await prepare_from_manifest(raw, bound, selection)
    assert not bridge["requests"]


async def test_bad_writer_configuration_is_redacted(bridge, monkeypatch):
    raw, bound, selection, _ = await inputs()
    bridge["requests"].clear()
    monkeypatch.setenv("KIX_WRITE_TIMEOUT", "PRIVATE-invalid")
    with pytest.raises(IntakeError) as error:
        await prepare_from_manifest(raw, bound, selection)
    assert "PRIVATE" not in str(error.value) and not bridge["requests"]


@pytest.mark.parametrize("drift", ["metadata", "config", "disabled"])
async def test_changes_during_writer_preflight_prevent_persistence(bridge, monkeypatch, drift):
    raw, bound, selection, _ = await inputs()
    original = asset_ops.prepare_update

    async def changed(**kwargs):
        def during_schema():
            if drift == "metadata":
                bridge["asset"]["Name"] = "changed"
            elif drift == "config":
                monkeypatch.setenv("KIX_WRITE_USERNAME", "other")
            else:
                monkeypatch.setenv("KIX_WRITE_ENABLED", "false")

        bridge["on_schema"] = during_schema
        return await original(**kwargs)

    monkeypatch.setattr(asset_ops, "prepare_update", changed)
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, selection)
    assert bridge["post_count"] == 0 and not list(asset_store.DIRECTORY.glob("[a-f0-9]*.json"))


@pytest.mark.parametrize(
    "mode", ["provenance_only", "snapshot_only", "field_revoked", "root_change"]
)
async def test_internal_writer_boundary_rechecks_scope(bridge, monkeypatch, mode):
    raw, bound, selection, _ = await inputs()
    original = asset_ops.prepare_update

    async def altered(**kwargs):
        if mode == "provenance_only":
            kwargs["expected_snapshot"] = None
        elif mode == "snapshot_only":
            kwargs["intake"] = None
        elif mode == "field_revoked":
            monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": ["General.Vendor"]}))
        else:
            kwargs["name"] = "unexpected"
        return await original(**kwargs)

    monkeypatch.setattr(asset_ops, "prepare_update", altered)
    with pytest.raises(IntakeError):
        await prepare_from_manifest(raw, bound, selection)
    assert bridge["post_count"] == 0


@pytest.mark.parametrize("mode", ["partial", "unknown", "keys", "scope", "path", "hierarchy"])
async def test_invalid_intake_storage_is_rejected(bridge, mode):
    raw, bound, selection, _ = await inputs()
    result = await prepare_from_manifest(raw, bound, selection)
    data = json.loads(read_private(asset_store.path_for(result["plan_id"])))
    if mode == "partial":
        data["proposal"]["intake"]["source"]["run_status"] = "partial"
    elif mode == "unknown":
        data["proposal"]["intake"]["evidence"]["model"] = {"kind": "O"}
    elif mode == "keys":
        data["proposal"]["intake"]["evidence"] = {
            "purpose": data["proposal"]["intake"]["evidence"]["model"]
        }
    elif mode == "scope":
        data["proposal"]["changes"]["General.Vendor"] = {"before": "x", "after": "y"}
    elif mode == "path":
        data["proposal"]["payload"]["Data"]["General"].pop("Model")
    else:
        data["proposal"]["payload"]["Data"]["General"] = "wrong"
    with pytest.raises(ValidationError):
        StoredAssetPlan.model_validate_json(json.dumps(data))


async def test_pending_intake_cannot_be_bypassed_by_new_preparation(bridge):
    raw, bound, selection, _ = await inputs()
    result = await prepare_from_manifest(raw, bound, selection)
    ids = {k: result[k] for k in ("plan_id", "sha256")}
    asset_store.approve_asset_plan(**ids)
    bridge["post_status"] = "timeout"
    with pytest.raises(KixError):
        await asset_ops.execute_asset(**ids, operation="update_asset")
    with pytest.raises(IntakeError, match="unresolved outcome"):
        await prepare_from_manifest(raw, bound, selection)
    assert bridge["post_count"] == 1
