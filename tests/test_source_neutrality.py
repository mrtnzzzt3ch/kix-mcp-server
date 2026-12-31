"""Source-neutral plan provenance and unchanged digests of plans saved by older versions."""

import ast
import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from test_asset_writes import asset_write as asset_write

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.asset_writes import AssetProposal, StoredAssetPlan
from kix_mcp_server.writes import asset_ops, asset_store

ROOT = Path(__file__).resolve().parents[1]


def neutral():
    from kix_mcp_server.models.provenance import ChangeProvenance

    return ChangeProvenance(
        source=dict(
            producer="independent-demo",
            reference="synthetic:report",
            revision="v1",
            observed_at="2026-11-29T10:00:00Z",
            run_status="complete",
        ),
        subject=dict(namespace="lab", key="test"),
        selected_fields=dict(inventory_tag="General.Model"),
        evidence=dict(
            inventory_tag=dict(
                method="external-observation",
                reference="synthetic:probe",
                observed_at="2026-11-29T10:00:00Z",
            )
        ),
    )


async def guard():
    from kix_mcp_server.models.asset_guards import AssetPreparationGuard

    config = asset_store.settings("update_asset")
    async with asset_ops.AssetDetailClient(config) as client:
        asset = await client.get_asset(1)
        version, schema = await client.get_version(1, asset.last_version_id, 4)
    return AssetPreparationGuard(
        target_url=config.base_url,
        writer_login=config.username,
        asset_id=1,
        asset_number=asset.asset_number,
        class_id=4,
        version_id=asset.last_version_id,
        definition_id=schema.definition_id,
        schema_sha256=schema.fingerprint,
        state_sha256=fingerprint(asset.model_dump(mode="json")),
        data_sha256=fingerprint(version["Data"]),
    )


async def prepared():
    return await asset_ops.prepare_update(
        asset_id=1,
        attributes={"General.Model": "new"},
        provenance=neutral(),
        expected_snapshot=await guard(),
    )


async def test_neutral_provenance_uses_existing_approval_execute_and_replay(asset_write):
    plan = await prepared()
    assert "intake" not in plan
    assert plan["provenance"]["source"]["producer"] == "independent-demo"
    assert plan["provenance"]["selected_fields"] == {"inventory_tag": "General.Model"}
    with pytest.raises((KixError, OSError)):
        await asset_ops.execute_asset(plan["plan_id"], plan["sha256"], "update_asset")
    assert asset_write["post_count"] == 0
    asset_store.approve_asset_plan(plan["plan_id"], plan["sha256"])
    receipt = await asset_ops.execute_asset(plan["plan_id"], plan["sha256"], "update_asset")
    assert receipt.asset_id == 1 and asset_write["post_count"] == 1
    posted = asset_write["post_payload"]
    assert "provenance" not in posted and "intake" not in posted
    count = len(asset_write["requests"])
    assert (await asset_ops.execute_asset(plan["plan_id"], plan["sha256"], "update_asset")).replayed
    assert len(asset_write["requests"]) == count


@pytest.mark.parametrize(
    "change", ["producer", "timestamp", "partial", "keys", "paths", "invalid_path", "method"]
)
def test_neutral_contract_rejects_invalid_or_ambiguous_evidence(change):
    from kix_mcp_server.models.provenance import ChangeProvenance

    raw = neutral().model_dump(mode="json")
    if change == "producer":
        raw["source"]["producer"] = "bad\nname"
    elif change == "timestamp":
        raw["source"]["observed_at"] = "2026-11-29T10:00:00"
    elif change == "partial":
        raw["source"]["run_status"] = "partial"
    elif change == "keys":
        raw["evidence"] = {"other": raw["evidence"]["inventory_tag"]}
    elif change == "paths":
        raw["selected_fields"]["other"] = "General.Model"
    elif change == "invalid_path":
        raw["selected_fields"]["inventory_tag"] = "General/Model"
    else:
        raw["evidence"]["inventory_tag"]["method"] = ""
    with pytest.raises(ValidationError):
        ChangeProvenance.model_validate(raw)


def test_general_write_layers_do_not_import_cmdb_contracts():
    for filename in (
        "models/asset_writes.py",
        "writes/asset_ops.py",
        "models/provenance.py",
        "models/asset_guards.py",
    ):
        tree = ast.parse((ROOT / "src/kix_mcp_server" / filename).read_text())
        assert not any(
            isinstance(n, ast.ImportFrom) and n.module and "cmdb" in n.module
            for n in ast.walk(tree)
        )


def legacy_proof():
    from kix_mcp_server.models.legacy_provenance import AssetIntakeProvenance

    return AssetIntakeProvenance(
        manifest_sha256="1" * 64,
        binding_sha256="2" * 64,
        comparison_sha256="3" * 64,
        selection_sha256="4" * 64,
        source=dict(
            kind="systemanalyse",
            reference="synthetic:report",
            revision="v1",
            observed_at="2026-11-29T10:00:00Z",
            run_status="complete",
        ),
        subject=dict(namespace="lab", key="test"),
        selected_fields=dict(model="General.Model"),
        evidence=dict(
            model=dict(kind="G", reference="synthetic:probe", observed_at="2026-11-29T10:00:00Z")
        ),
    )


def test_saved_intake_digest_is_unchanged_after_codec_extraction():
    p = AssetProposal(
        operation="update_asset",
        plan_id="a" * 32,
        target_url="https://example.invalid/api/v1",
        writer_login="writer",
        expires_at=2000000000,
        class_id=4,
        definition_id=19,
        schema_hash="b" * 64,
        allowed_fields=("General.Model",),
        asset_id=1,
        before_state=dict(name="Synthetic", deployment_state_id=16, incident_state_id=1),
        before_data_hash="c" * 64,
        payload=dict(
            Name="Synthetic", DeplStateID=16, InciStateID=1, Data=dict(General=dict(Model="new"))
        ),
        changes={"General.Model": dict(before="old", after="new")},
        intake=legacy_proof(),
    )
    assert "provenance" not in p.model_dump(mode="json")
    assert (
        fingerprint(p.model_dump(mode="json"))
        == "eee20b3911c16f54a638acf2af90d17e6879a5e1b09b3ed52923842e7f00315b"
    )
    assert AssetProposal.model_validate_json(p.model_dump_json()) == p


@pytest.mark.parametrize("mutation", ["both", "root", "scope", "path", "after"])
async def test_neutral_plan_cannot_hide_mutations(asset_write, mutation):
    from kix_mcp_server.local_files import read_private

    plan = await prepared()
    raw = json.loads(read_private(asset_store.path_for(plan["plan_id"])))
    p = raw["proposal"]
    if mutation == "both":
        p["intake"] = legacy_proof().model_dump(mode="json")
    elif mutation == "root":
        p["payload"]["Name"] = "Changed"
    elif mutation == "scope":
        p["changes"]["General.Vendor"] = dict(before="old", after="new")
    elif mutation == "path":
        del p["payload"]["Data"]["General"]["Model"]
    else:
        p["changes"]["General.Model"]["after"] = "different"
    with pytest.raises(ValidationError):
        AssetProposal.model_validate_json(json.dumps(p))
    assert asset_write["post_count"] == 0


async def test_two_provenance_arguments_rejected_before_auth(asset_write):
    snapshot = await guard()
    before = len(asset_write["requests"])
    with pytest.raises(KixError, match="one provenance"):
        await asset_ops.prepare_update(
            asset_id=1,
            attributes={"General.Model": "new"},
            intake=legacy_proof(),
            provenance=neutral(),
            expected_snapshot=snapshot,
        )
    assert len(asset_write["requests"]) == before


@pytest.mark.parametrize("change", ["tamper", "hidden", "expired", "drift", "pending"])
async def test_neutral_provenance_keeps_safety_guards(asset_write, change, monkeypatch):
    from kix_mcp_server.local_files import read_private, save_journal

    plan = await prepared()
    path = asset_store.path_for(plan["plan_id"])
    if change != "hidden":
        asset_store.approve_asset_plan(plan["plan_id"], plan["sha256"])
    if change in ("tamper", "hidden", "expired"):
        raw = json.loads(read_private(path))
        if change == "tamper":
            raw["proposal"]["provenance"]["source"]["revision"] = "v2"
        elif change == "hidden":
            raw["proposal"]["payload"]["Data"]["General"]["Vendor"] = "Hidden"
        else:
            raw["proposal"]["expires_at"] = 1
        save_journal(path, StoredAssetPlan.model_validate_json(json.dumps(raw)))
        if change == "hidden":
            plan = asset_store.inspect_asset_plan(plan["plan_id"])
            asset_store.approve_asset_plan(plan["plan_id"], plan["sha256"])
    elif change == "drift":
        asset_write["data"]["General"]["Model"] = "intervening"
    else:
        asset_write["post_status"] = "timeout"
        with pytest.raises(KixError):
            await asset_ops.execute_asset(plan["plan_id"], plan["sha256"], "update_asset")
        assert asset_write["post_count"] == 1
    with pytest.raises(KixError):
        await asset_ops.execute_asset(plan["plan_id"], plan["sha256"], "update_asset")
    assert asset_write["post_count"] == (1 if change == "pending" else 0)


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


@pytest.mark.parametrize(
    "change",
    ["target", "writer", "asset", "scope", "root", "unapproved", "no_guard", "no_provenance"],
)
async def test_provenance_scope_is_checked_before_network(asset_write, monkeypatch, change):
    snapshot = await guard()
    before = len(asset_write["requests"])
    arguments = dict(
        asset_id=1,
        attributes={"General.Model": "new"},
        provenance=neutral(),
        expected_snapshot=snapshot,
    )
    if change == "target":
        arguments["expected_snapshot"] = snapshot.model_copy(
            update={"target_url": "https://other.invalid/api/v1"}
        )
    elif change == "writer":
        arguments["expected_snapshot"] = snapshot.model_copy(update={"writer_login": "other"})
    elif change == "asset":
        arguments["expected_snapshot"] = snapshot.model_copy(update={"asset_id": 2})
    elif change == "scope":
        arguments["attributes"] = {"General.Vendor": "new"}
    elif change == "root":
        arguments["name"] = "unexpected"
    elif change == "unapproved":
        monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": ["General.Vendor"]}))
    elif change == "no_guard":
        arguments["expected_snapshot"] = None
    else:
        arguments["provenance"] = None
    with pytest.raises(KixError):
        await asset_ops.prepare_update(**arguments)
    assert len(asset_write["requests"]) == before


@pytest.mark.parametrize("drift", ["data", "metadata", "config"])
async def test_changes_since_or_during_preparation_store_no_plan(asset_write, monkeypatch, drift):
    snapshot = await guard()
    if drift == "data":
        asset_write["data"]["General"]["Model"] = "intervening"
    else:

        def during_schema():
            if drift == "metadata":
                asset_write["asset"]["Name"] = "changed"
            else:
                monkeypatch.setenv("KIX_WRITE_TIMEOUT", "20")

        asset_write["on_schema"] = during_schema
    with pytest.raises(KixError, match="changed"):
        await asset_ops.prepare_update(
            asset_id=1,
            attributes={"General.Model": "new"},
            provenance=neutral(),
            expected_snapshot=snapshot,
        )
    assert asset_write["post_count"] == 0
    assert not list(asset_store.DIRECTORY.glob("[a-f0-9]*.json"))


async def test_saved_intake_plan_still_shows_origin(asset_write):
    plan = await asset_ops.prepare_update(
        asset_id=1,
        attributes={"General.Model": "new"},
        intake=legacy_proof(),
        expected_snapshot=await guard(),
    )
    shown = asset_store.inspect_asset_plan(plan["plan_id"])
    assert shown["intake"]["selected_fields"] == {"model": "General.Model"}
    assert "provenance" not in shown


@pytest.mark.parametrize("change", ["partial", "unknown", "attributed_unknown", "undated", "zone"])
def test_saved_intake_origin_rejects_incomplete_evidence(change):
    from kix_mcp_server.models.legacy_provenance import AssetIntakeProvenance

    raw = legacy_proof().model_dump(mode="json")
    if change == "partial":
        raw["source"]["run_status"] = "partial"
    elif change == "unknown":
        raw["evidence"]["model"] = {"kind": "O"}
    elif change == "attributed_unknown":
        raw["evidence"]["model"]["kind"] = "O"
    elif change == "undated":
        del raw["evidence"]["model"]["observed_at"]
    else:
        raw["source"]["observed_at"] = "2026-11-29T10:00:00"
    with pytest.raises(ValidationError):
        AssetIntakeProvenance.model_validate(raw)
