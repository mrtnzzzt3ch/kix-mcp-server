"""Source-neutral plan provenance and optional adapter distribution boundaries."""

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError
from test_asset_writes import asset_write as asset_write

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.asset_writes import AssetProposal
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


def test_json_paths_do_not_import_yaml_adapter():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import kix_mcp_server.cmdb_prepare; "
            "assert 'kix_mcp_server.cmdb_export' not in sys.modules; "
            "assert not any(n.startswith('kix_systemanalyse_adapter') for n in sys.modules)",
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr


def test_optional_adapter_is_a_separate_distribution():
    import importlib.metadata
    import tomllib

    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert not any(d.lower().startswith("pyyaml") for d in project["project"]["dependencies"])
    distribution = importlib.metadata.distribution("kix-systemanalyse-adapter")
    adapter_project = tomllib.loads(
        (ROOT / "examples/systemanalyse-adapter/pyproject.toml").read_text()
    )
    assert distribution.version == adapter_project["project"]["version"]
    import kix_systemanalyse_adapter.adapter as adapter

    assert "examples/systemanalyse-adapter" in str(Path(adapter.__file__).resolve())
    assert "import yaml" not in (ROOT / "src/kix_mcp_server/cmdb_export.py").read_text()


def test_export_without_optional_adapter_is_controlled(tmp_path):
    script = """
import importlib.abc, sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, *args):
        if fullname.startswith('kix_systemanalyse_adapter'):
            raise ModuleNotFoundError('blocked', name=fullname)
sys.meta_path.insert(0, Block())
from kix_mcp_server.server import create_server
create_server()
from kix_mcp_server.cmdb_intake import main
raise SystemExit(main(sys.argv[1:]))
"""
    source = tmp_path / "source.yml"
    source.write_text("schema: 1\nci: {}")
    review = tmp_path / "review.json"
    review.write_text("{}")
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            "export-systemanalyse",
            str(source),
            "--review",
            str(review),
            "--output",
            str(tmp_path / "output.json"),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 2
    assert "kix-systemanalyse-adapter" in result.stderr
    assert "Traceback" not in result.stderr and result.stdout == ""
    assert not (tmp_path / "output.json").exists()


def legacy_proof():
    from kix_mcp_server.models.cmdb_plans import AssetIntakeProvenance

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
    from kix_mcp_server.models.asset_writes import StoredAssetPlan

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


def test_missing_adapter_import_is_redacted_in_process(monkeypatch):
    from kix_mcp_server.cmdb_export import export_systemanalyse
    from kix_mcp_server.cmdb_intake import IntakeError

    monkeypatch.setitem(sys.modules, "kix_systemanalyse_adapter.adapter", None)
    with pytest.raises(IntakeError, match="Optional kix-systemanalyse-adapter"):
        export_systemanalyse(b"private input", b"private review")
