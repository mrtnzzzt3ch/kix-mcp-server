"""Explicit read-only comparison; local binding is not a business write approval."""

import hashlib

from pydantic import ValidationError

from kix_mcp_server.api.asset_details import AssetDetailClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.asset_config import AssetPolicy, check_asset_reader_target
from kix_mcp_server.cmdb_contracts import parse_model
from kix_mcp_server.cmdb_intake import IntakeError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.asset_schema import (
    fingerprint,
    selected_attributes,
    validate_paths,
    validate_value,
)
from kix_mcp_server.models.cmdb_intake import IntakeManifest
from kix_mcp_server.models.cmdb_reconcile import AssetBinding


def public_summary(report: dict) -> dict:
    counts = {k: 0 for k in ("same", "unknown", "not_provided", "fill_candidate", "conflict")}
    for row in report["fields"]:
        counts[row["status"]] += 1
    return {
        k: report[k]
        for k in (
            "status",
            "manifest_sha256",
            "binding_sha256",
            "source_run_status",
            "network_checked",
            "freshness_checked",
            "review_required",
            "ready_for_write",
            "unmapped_fact_count",
            "unprocessed_relation_count",
        )
    } | {"counts": counts}


async def compare_manifest(raw: bytes, binding_raw: bytes) -> dict:
    manifest = parse_model(raw, IntakeManifest)
    binding = parse_model(binding_raw, AssetBinding)
    digest = hashlib.sha256(raw).hexdigest()
    if binding.manifest_sha256 != digest or binding.subject != manifest.subject:
        raise IntakeError("CMDB binding does not match manifest digest and identity.")
    report = dict(
        report_version=1,
        manifest_sha256=digest,
        binding_sha256=hashlib.sha256(binding_raw).hexdigest(),
        source_run_status=manifest.source.run_status,
        status="blocked_source",
        network_checked=False,
        freshness_checked=False,
        review_required=True,
        ready_for_write=False,
        unmapped_fact_count=sum(f.key not in binding.fields for f in manifest.facts),
        unprocessed_relation_count=len(manifest.relations),
        fields=[],
        asset=None,
    )
    if manifest.source.run_status != "complete":
        return report
    try:
        policy = AssetPolicy()
        approved = policy.paths(binding.class_id)
        if not set(binding.fields.values()) <= set(approved):
            raise KixError("CMDB mapped fields are not in the local asset read policy.")
        settings = check_asset_reader_target(KixSettings(), policy)
        if str(settings.base_url).rstrip("/") != str(binding.target_url).rstrip("/"):
            raise KixError("CMDB binding does not match the configured API target.")
        async with AssetDetailClient(settings) as client:
            asset = await client.get_asset(binding.asset_id)
            if asset.asset_number != binding.asset_number or asset.class_id != binding.class_id:
                raise KixError("CMDB asset number or class no longer matches the binding.")
            version, schema = await client.get_version(
                asset.asset_id, asset.last_version_id, asset.class_id
            )
            latest = await client.get_schema(asset.class_id)
            if (
                schema.definition_id != latest.definition_id
                or schema.fingerprint != latest.fingerprint
            ):
                raise KixError("CMDB asset version uses a different class definition.")
            paths = tuple(binding.fields.values())
            fields = validate_paths(schema, paths)
            current = selected_attributes(version["Data"], schema, paths)
            final = await client.get_asset(binding.asset_id)
            if final.model_dump() != asset.model_dump():
                raise KixError("CMDB asset metadata changed during comparison; no retry performed.")
        facts = {f.key: f for f in manifest.facts}
        rows = []
        for key, path in binding.fields.items():
            fact = facts.get(key)
            observed = fact.value if fact else None
            before = current[path]
            if fact is None:
                status = "not_provided"
            elif fact.evidence.kind == "O":
                status = "unknown"
            else:
                validate_value(fields[path], observed)
                status = (
                    "same"
                    if before == observed
                    else "fill_candidate"
                    if before in (None, "", [])
                    else "conflict"
                )
            rows.append(
                dict(
                    fact_key=key,
                    path=path,
                    status=status,
                    current_value=before,
                    observed_value=observed,
                    evidence=fact.evidence.model_dump() if fact else None,
                )
            )
        report.update(
            status="compared",
            network_checked=True,
            fields=rows,
            asset=dict(
                asset_id=asset.asset_id,
                asset_number=asset.asset_number,
                class_id=asset.class_id,
                version_id=asset.last_version_id,
                definition_id=schema.definition_id,
                schema_sha256=schema.fingerprint,
                state_sha256=fingerprint(asset.model_dump(mode="json")),
                data_sha256=fingerprint(version["Data"]),
            ),
        )
        return report
    except KixError as error:
        raise IntakeError(str(error)) from None
    except (ValidationError, ValueError, OSError):
        raise IntakeError("Invalid local CMDB reader configuration or comparison.") from None
