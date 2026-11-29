"""Recompute reviewed deltas and prepare an unapproved existing asset plan, never execute."""

import hashlib

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.cmdb_contracts import parse_model
from kix_mcp_server.cmdb_files import private_json_bytes
from kix_mcp_server.cmdb_intake import IntakeError
from kix_mcp_server.cmdb_reconcile import compare_manifest
from kix_mcp_server.models.cmdb_intake import IntakeManifest
from kix_mcp_server.models.cmdb_plans import (
    AssetIntakeProvenance,
    AssetPreparationGuard,
    DeltaSelection,
)
from kix_mcp_server.models.cmdb_reconcile import AssetBinding
from kix_mcp_server.writes import asset_ops, asset_store


async def prepare_from_manifest(raw: bytes, binding_raw: bytes, selection_raw: bytes) -> dict:
    manifest = parse_model(raw, IntakeManifest)
    binding = parse_model(binding_raw, AssetBinding)
    selection = parse_model(selection_raw, DeltaSelection)
    manifest_sha = hashlib.sha256(raw).hexdigest()
    binding_sha = hashlib.sha256(binding_raw).hexdigest()
    if (
        binding.manifest_sha256 != manifest_sha
        or selection.manifest_sha256 != manifest_sha
        or selection.binding_sha256 != binding_sha
        or manifest.subject != binding.subject
        or manifest.source.run_status != "complete"
        or not selection.decisions.keys() <= binding.fields.keys()
    ):
        raise IntakeError("CMDB source, target binding or selection does not match.")
    try:
        config = asset_store.settings("update_asset")
        if (
            str(config.base_url).rstrip("/") != str(binding.target_url).rstrip("/")
            or config.username != selection.writer_login
        ):
            raise KixError("CMDB selection does not match the writer target/account.")
        paths = config.paths(binding.class_id)
        if not {binding.fields[k] for k in selection.decisions} <= set(paths):
            raise KixError("CMDB selected fields are outside the writer allowlist.")
        report = await compare_manifest(raw, binding_raw)
        if hashlib.sha256(private_json_bytes(report)).hexdigest() != selection.comparison_sha256:
            raise KixError("CMDB comparison changed since local selection review.")
        rows = {r["fact_key"]: r for r in report["fields"]}
        facts = {f.key: f for f in manifest.facts}
        attributes = {}
        for key, decision in selection.decisions.items():
            row = rows[key]
            expected_status = "fill_candidate" if decision == "fill" else "conflict"
            if row["status"] != expected_status:
                raise KixError("CMDB decision does not match a selected, known changed field.")
            value = facts[key].value
            values = value if isinstance(value, list) else [value]
            if any(not isinstance(v, str) or not v.strip() for v in values):
                raise KixError("CMDB selected values must not be empty or unknown.")
            attributes[row["path"]] = value
        intake = AssetIntakeProvenance(
            manifest_sha256=manifest_sha,
            binding_sha256=binding_sha,
            comparison_sha256=selection.comparison_sha256,
            selection_sha256=hashlib.sha256(selection_raw).hexdigest(),
            source=manifest.source,
            subject=manifest.subject,
            selected_fields={k: binding.fields[k] for k in selection.decisions},
            evidence={k: facts[k].evidence for k in selection.decisions},
        )
        guard = AssetPreparationGuard(
            target_url=binding.target_url,
            writer_login=selection.writer_login,
            **report["asset"],
        )
        preview = await asset_ops.prepare_update(
            asset_id=binding.asset_id, attributes=attributes, intake=intake, expected_snapshot=guard
        )
        return dict(
            status="prepared",
            plan_id=preview["plan_id"],
            sha256=preview["sha256"],
            expires_at=preview["expires_at"],
            field_count=len(attributes),
            approval_required=True,
            review_required=True,
            ready_for_write=False,
        )
    except KixError as error:
        raise IntakeError(str(error)) from None
    except (ValidationError, ValueError, OSError):
        raise IntakeError("Invalid local CMDB selection or writer preparation.") from None
