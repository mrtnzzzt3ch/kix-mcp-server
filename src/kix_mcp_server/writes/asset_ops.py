"""Asset create/update flow; version payloads preserve supported unselected values privately."""

import time
import uuid

from kix_mcp_server.api.asset_details import AssetDetailClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import read_private, save_journal
from kix_mcp_server.models.asset_guards import AssetPreparationGuard
from kix_mcp_server.models.asset_schema import (
    build_data,
    equivalent_data,
    fingerprint,
    flat_data,
    validate_paths,
)
from kix_mcp_server.models.asset_writes import (
    AssetProposal,
    AssetReceipt,
    StoredAssetPlan,
)
from kix_mcp_server.models.legacy_provenance import AssetIntakeProvenance
from kix_mcp_server.models.provenance import ChangeProvenance
from kix_mcp_server.models.write_plans import PlanApproval
from kix_mcp_server.writes import asset_contacts, asset_references
from kix_mcp_server.writes import asset_store as store
from kix_mcp_server.writes.asset_choices import bind_choices, check_policy, same_guard


def proposed_version(
    schema, paths, *, old, attributes, name, deployment_state_id, incident_state_id
):
    from kix_mcp_server.models.asset_validation import assess_version

    issues, payload = assess_version(
        schema,
        paths,
        old=old,
        attributes=attributes,
        name=name,
        deployment_state_id=deployment_state_id,
        incident_state_id=incident_state_id,
    )
    if issues:
        raise KixError(issues[0].message)
    return payload


async def prepare_asset(
    *, class_id: int, name: str, deployment_state_id: int, incident_state_id: int, attributes: dict
) -> dict:
    config = store.settings("create_asset")
    paths = config.paths(class_id)
    if (
        deployment_state_id not in config.asset_deployment_state_ids
        or incident_state_id not in config.asset_incident_state_ids
    ):
        raise KixError("Asset status is not locally approved.")
    with store.target_guard(str(config.base_url), "create_asset", class_id):
        async with AssetDetailClient(config) as client:
            schema = await client.get_schema(class_id)
            payload = proposed_version(
                schema,
                paths,
                old={},
                attributes=attributes,
                name=name,
                deployment_state_id=deployment_state_id,
                incident_state_id=incident_state_id,
            )
            choice_guard = await bind_choices(client, config, schema, payload, {}, attributes)
            contact_guard = await asset_contacts.bind_contacts(
                client, config, schema, payload, {}, attributes
            )
            reference_guard = await asset_references.bind_references(
                client, config, schema, payload, {}, attributes
            )
        normalized = flat_data(payload.Data, schema)
        changes = {
            key: {"before": None, "after": normalized.get(key, value)}
            for key, value in attributes.items()
        }
        changes.update(
            {
                "@name": {"before": None, "after": payload.Name},
                "@deployment_state_id": {"before": None, "after": payload.DeplStateID},
                "@incident_state_id": {"before": None, "after": payload.InciStateID},
            }
        )
        from kix_mcp_server.workbench_config import current_binding

        p = AssetProposal(
            local_binding=current_binding("create_asset"),
            cmdb_policy_digest=config._cmdb_digest,
            operation="create_asset",
            plan_id=uuid.uuid4().hex,
            target_url=config.base_url,
            writer_login=config.username,
            expires_at=int(time.time()) + 900,
            class_id=class_id,
            definition_id=schema.definition_id,
            schema_hash=schema.fingerprint,
            allowed_fields=paths,
            payload=payload,
            changes=changes,
            choice_guard=choice_guard,
            contact_guard=contact_guard,
            reference_guard=reference_guard,
        )
        check_policy(p.choice_guard, store.settings(p.operation))
        asset_contacts.check_policy(p.contact_guard, store.settings(p.operation))
        asset_references.check_policy(p.reference_guard, store.settings(p.operation))
        store.check(StoredAssetPlan(proposal=p), fingerprint(p.model_dump(mode="json")), config)
        return store.persist(p)


async def prepare_update(
    *,
    asset_id: int,
    attributes: dict | None = None,
    name: str | None = None,
    deployment_state_id: int | None = None,
    incident_state_id: int | None = None,
    intake: AssetIntakeProvenance | None = None,
    provenance: ChangeProvenance | None = None,
    expected_snapshot: AssetPreparationGuard | None = None,
) -> dict:
    if intake is not None and provenance is not None:
        raise KixError("Choose one provenance format.")
    metadata = intake if intake is not None else provenance
    if (metadata is None) != (expected_snapshot is None):
        raise KixError("CMDB provenance and snapshot guard must be supplied together.")
    config = store.settings("update_asset")
    if metadata is not None:
        if (
            str(expected_snapshot.target_url).rstrip("/") != str(config.base_url).rstrip("/")
            or expected_snapshot.writer_login != config.username
            or expected_snapshot.asset_id != asset_id
            or set(metadata.selected_fields.values()) != set(attributes or {})
            or any(v is not None for v in (name, deployment_state_id, incident_state_id))
        ):
            raise KixError("CMDB writer, target or selected attribute scope changed.")
        if not set(attributes or {}) <= set(config.paths(expected_snapshot.class_id)):
            raise KixError("CMDB selected attributes are not approved for this writer.")
    if (
        not attributes
        and name is None
        and deployment_state_id is None
        and incident_state_id is None
    ):
        raise KixError("At least one asset change is required.")
    with store.target_guard(str(config.base_url), "update_asset", asset_id):
        async with AssetDetailClient(config) as client:
            asset = await client.get_asset(asset_id)
            paths = config.paths(asset.class_id)
            if not asset.changed_at:
                raise KixError("Asset last-change timestamp is unavailable.")
            version, old_schema = await client.get_version(
                asset_id, asset.last_version_id, asset.class_id
            )
            schema = await client.get_schema(asset.class_id)
            if metadata is not None:
                guard = expected_snapshot
                if (
                    asset.asset_number != guard.asset_number
                    or asset.class_id != guard.class_id
                    or asset.last_version_id != guard.version_id
                    or schema.definition_id != guard.definition_id
                    or schema.fingerprint != guard.schema_sha256
                    or fingerprint(asset.model_dump(mode="json")) != guard.state_sha256
                    or fingerprint(version["Data"]) != guard.data_sha256
                ):
                    raise KixError("CMDB asset snapshot changed between reader and writer.")
                final = await client.get_asset(asset_id)
                if final != asset:
                    raise KixError("CMDB asset metadata changed during writer preparation.")
                if store.settings("update_asset") != config:
                    raise KixError("CMDB writer configuration changed during preparation.")
            if old_schema != schema:
                raise KixError(
                    "Asset definition differs from the current class; no implicit migration."
                )
            old = flat_data(version["Data"], schema)
            payload = proposed_version(
                schema,
                paths,
                old=old,
                attributes=attributes or {},
                name=asset.name if name is None else name,
                deployment_state_id=asset.deployment_state_id
                if deployment_state_id is None
                else deployment_state_id,
                incident_state_id=asset.incident_state_id
                if incident_state_id is None
                else incident_state_id,
            )
            choice_guard = await bind_choices(
                client, config, schema, payload, old, attributes or {}
            )
            contact_guard = await asset_contacts.bind_contacts(
                client, config, schema, payload, old, attributes or {}
            )
            reference_guard = await asset_references.bind_references(
                client, config, schema, payload, old, attributes or {}, asset_id
            )
        normalized = flat_data(payload.Data, schema)
        changes = {
            k: {"before": old.get(k), "after": normalized.get(k, v)}
            for k, v in (attributes or {}).items()
            if old.get(k) != normalized.get(k)
        }
        for key, before, after in (
            ("@name", asset.name, payload.Name),
            ("@deployment_state_id", asset.deployment_state_id, payload.DeplStateID),
            ("@incident_state_id", asset.incident_state_id, payload.InciStateID),
        ):
            if before != after:
                changes[key] = {"before": before, "after": after}
        if not changes:
            raise KixError("Asset already has the proposed values; no write planned.")
        from kix_mcp_server.workbench_config import current_binding

        p = AssetProposal(
            local_binding=current_binding("update_asset"),
            cmdb_policy_digest=config._cmdb_digest,
            operation="update_asset",
            plan_id=uuid.uuid4().hex,
            target_url=config.base_url,
            writer_login=config.username,
            expires_at=int(time.time()) + 900,
            class_id=asset.class_id,
            definition_id=schema.definition_id,
            schema_hash=schema.fingerprint,
            allowed_fields=paths,
            asset_id=asset_id,
            choice_guard=choice_guard,
            contact_guard=contact_guard,
            reference_guard=reference_guard,
            before_state=asset.model_dump(mode="json"),
            before_data_hash=fingerprint(old),
            payload=payload,
            changes=changes,
            intake=intake,
            provenance=provenance,
        )
        check_policy(p.choice_guard, store.settings(p.operation))
        asset_contacts.check_policy(p.contact_guard, store.settings(p.operation))
        asset_references.check_policy(p.reference_guard, store.settings(p.operation))
        store.check(StoredAssetPlan(proposal=p), fingerprint(p.model_dump(mode="json")), config)
        return store.persist(p)


async def execute_asset(plan_id: str, sha256: str, operation: str) -> AssetReceipt:
    config = store.settings(operation)
    with store.locked_plan(plan_id) as (path, stored):
        p = stored.proposal
        if p.operation != operation:
            raise KixError("Asset plan operation does not match this tool.")
        store.check(stored, sha256, config)
        approval = PlanApproval.model_validate_json(
            read_private(store.directory() / f"{plan_id}.approval.json")
        )
        if approval.plan_id != plan_id or approval.sha256 != sha256:
            raise KixError("Local approval does not match this asset plan.")
        if stored.status == "confirmed":
            receipt = stored.receipt
            if receipt is None or (receipt.plan_id, receipt.operation, receipt.asset_id) != (
                plan_id,
                operation,
                stored.asset_id,
            ):
                raise KixError("Confirmed asset receipt has invalid bindings.")
            if stored.receipt_hash != fingerprint(receipt.model_dump(mode="json")) or (
                p.asset_id is not None and receipt.asset_id != p.asset_id
            ):
                raise KixError("Stored asset receipt integrity check failed.")
            return receipt.model_copy(update={"replayed": True})
        if stored.status == "pending":
            raise KixError("Asset outcome is uncertain; no new write sent.")
        target = p.class_id if operation == "create_asset" else p.asset_id
        with store.target_guard(str(config.base_url), operation, target) as pending:
            async with AssetDetailClient(config) as client:
                schema = await client.get_schema(p.class_id)
                if schema.definition_id != p.definition_id or schema.fingerprint != p.schema_hash:
                    raise KixError("Asset class definition changed since preview.")
                validate_paths(schema, p.allowed_fields)
                expected = flat_data(p.payload.Data, schema)
                build_data(expected, schema)
                before_values = {}
                if operation == "update_asset":
                    current = await client.get_asset(p.asset_id)
                    version, current_schema = await client.get_version(
                        p.asset_id, current.last_version_id, p.class_id
                    )
                    if (
                        current.model_dump(mode="json") != p.before_state
                        or current_schema != schema
                        or fingerprint(flat_data(version["Data"], schema)) != p.before_data_hash
                    ):
                        raise KixError("Asset or preserved attributes changed since preview.")
                    before_values = flat_data(version["Data"], schema)
                    metadata = p.intake if p.intake is not None else p.provenance
                    if metadata is not None:
                        current_values = flat_data(version["Data"], schema)
                        changed_paths = {
                            key
                            for key in set(current_values) | set(expected)
                            if current_values.get(key) != expected.get(key)
                        }
                        if changed_paths != set(metadata.selected_fields.values()) or any(
                            p.changes[key]["before"] != current_values.get(key)
                            for key in changed_paths
                        ):
                            raise KixError(
                                "Asset intake changes exceed or differ from selected attributes."
                            )
                same_guard(
                    p.choice_guard,
                    await bind_choices(client, config, schema, p.payload, before_values, p.changes),
                )
                asset_contacts.same_guard(
                    p.contact_guard,
                    await asset_contacts.bind_contacts(
                        client, config, schema, p.payload, before_values, p.changes
                    ),
                )
                asset_references.same_guard(
                    p.reference_guard,
                    await asset_references.bind_references(
                        client, config, schema, p.payload, before_values, p.changes, p.asset_id
                    ),
                )
                # Re-load all opt-ins, policies and credentials after network preflight.
                fresh = store.settings(operation)
                store.check(stored, sha256, fresh)
                if fresh != config:
                    raise KixError("Asset write configuration changed during preflight.")
                current_approval = PlanApproval.model_validate_json(
                    read_private(store.directory() / f"{plan_id}.approval.json")
                )
                if current_approval != approval:
                    raise KixError("Asset approval changed during preflight.")
                stored = stored.model_copy(update={"status": "pending"})
                save_journal(path, stored)
                save_journal(pending, approval)
                if operation == "create_asset":
                    asset_id = await client.create_asset(p.class_id, p.payload)
                    returned_version = None
                else:
                    asset_id = p.asset_id
                    returned_version = await client.update_asset(asset_id, p.payload)
                stored = stored.model_copy(update={"asset_id": asset_id})
                save_journal(path, stored)
                after = await client.get_asset(asset_id)
                data, verified_schema = await client.get_version(
                    asset_id, after.last_version_id, p.class_id
                )
                if (
                    after.class_id != p.class_id
                    or after.name != p.payload.Name
                    or after.deployment_state_id != p.payload.DeplStateID
                    or after.incident_state_id != p.payload.InciStateID
                    or verified_schema != schema
                    or not equivalent_data(expected, flat_data(data["Data"], schema), schema)
                    or (returned_version is not None and returned_version != after.last_version_id)
                    or (
                        p.before_state is not None
                        and after.asset_number != p.before_state["asset_number"]
                    )
                ):
                    raise KixError("Asset write could not be fully verified; outcome uncertain.")
                same_guard(
                    p.choice_guard,
                    await bind_choices(client, config, schema, p.payload, before_values, p.changes),
                )
                asset_contacts.same_guard(
                    p.contact_guard,
                    await asset_contacts.bind_contacts(
                        client, config, schema, p.payload, before_values, p.changes
                    ),
                )
                asset_references.same_guard(
                    p.reference_guard,
                    await asset_references.bind_references(
                        client, config, schema, p.payload, before_values, p.changes, p.asset_id
                    ),
                )
                receipt = AssetReceipt(
                    operation=operation,
                    plan_id=plan_id,
                    asset_id=asset_id,
                    asset_number=after.asset_number,
                    version_id=after.last_version_id,
                )
                save_journal(
                    path,
                    stored.model_copy(
                        update={
                            "status": "confirmed",
                            "receipt": receipt,
                            "receipt_hash": fingerprint(receipt.model_dump(mode="json")),
                        }
                    ),
                )
            pending.unlink()
    return receipt


async def validate_asset_draft(
    operation,
    *,
    class_id=None,
    asset_id=None,
    attributes=None,
    name=None,
    deployment_state_id=None,
    incident_state_id=None,
):
    """Nonpersisting check with the same writer identity and schema rules as Prepare."""
    from kix_mcp_server.asset_config import AssetWriteSwitch
    from kix_mcp_server.models.asset_validation import (
        AssetValidationReport,
        assess_version,
        issue,
        unchanged_fields,
    )

    report = AssetValidationReport(operation=operation)
    switch = AssetWriteSwitch()
    enabled = (
        switch.asset_create_enabled if operation == "create_asset" else switch.asset_update_enabled
    )
    if not switch.enabled or not enabled:
        report.issues.append(
            issue(
                "policy_blocked",
                "@operation",
                "Asset writing is disabled or unavailable locally for this operation.",
            )
        )
        return report
    config = store.settings(operation)
    if operation == "create_asset" and class_id is None:
        report.issues.append(
            issue("missing_required", "@class_id", "An explicit asset class ID is required.")
        )
        return report
    old = {}
    before = None
    # Create class policy is checked before connecting; update class is bound by target GET.
    if operation == "create_asset" and str(class_id) not in config.asset_fields:
        report.issues.append(
            issue("policy_blocked", "@class_id", "Asset write class is not in the local allowlist.")
        )
        return report
    async with AssetDetailClient(config) as client:
        if operation == "update_asset":
            asset = await client.get_asset(asset_id)
            class_id = asset.class_id
            if str(class_id) not in config.asset_fields:
                report.issues.append(
                    issue(
                        "policy_blocked",
                        "@class_id",
                        "Asset write class is not in the local allowlist.",
                    )
                )
                return report
            version, old_schema = await client.get_version(
                asset_id, asset.last_version_id, class_id
            )
            schema = await client.get_schema(class_id)
            if old_schema != schema:
                report.issues.append(
                    issue(
                        "schema_drift",
                        "@schema",
                        "Asset definition differs from the current class; no implicit migration.",
                    )
                )
                return report
            if not asset.changed_at:
                report.issues.append(
                    issue(
                        "missing_snapshot",
                        "@asset_id",
                        "Asset last-change timestamp is unavailable.",
                    )
                )
                return report
            try:
                old = flat_data(version["Data"], schema)
            except KixError:
                report.issues.append(
                    issue(
                        "unsupported_existing_data",
                        "@attributes",
                        "Existing asset data cannot be preserved safely.",
                    )
                )
                return report
            before = {
                "@name": asset.name,
                "@deployment_state_id": asset.deployment_state_id,
                "@incident_state_id": asset.incident_state_id,
            }
            name = asset.name if name is None else name
            deployment_state_id = (
                asset.deployment_state_id if deployment_state_id is None else deployment_state_id
            )
            incident_state_id = (
                asset.incident_state_id if incident_state_id is None else incident_state_id
            )
        else:
            schema = await client.get_schema(class_id)
        report.checked = True
        issues, payload = assess_version(
            schema,
            config.paths(class_id),
            old=old,
            attributes=attributes or {},
            name=name,
            deployment_state_id=deployment_state_id,
            incident_state_id=incident_state_id,
        )
        report.issues.extend(issues)
        for path, value, allowed in (
            ("@deployment_state_id", deployment_state_id, config.asset_deployment_state_ids),
            ("@incident_state_id", incident_state_id, config.asset_incident_state_ids),
        ):
            if value is not None and value not in allowed:
                report.issues.append(
                    issue("policy_blocked", path, "Asset status is not locally approved.")
                )
        if not report.issues and before is not None:
            report.unchanged = unchanged_fields(schema, old, attributes or {}, payload, before)
            if len(report.unchanged) == len(attributes or {}) + 3:
                report.issues.append(
                    issue(
                        "no_change",
                        "@asset_id",
                        "Asset already has the proposed values; no write planned.",
                    )
                )
        if not report.issues:
            from kix_mcp_server.models.asset_choices import ChoiceError
            from kix_mcp_server.models.asset_contact_writes import ContactError
            from kix_mcp_server.models.asset_references import AssetReferenceError

            try:
                guard = await bind_choices(client, config, schema, payload, old, attributes or {})
                check_policy(guard, store.settings(operation))
            except ChoiceError as error:
                report.issues.append(issue("choice_blocked", "@attributes", str(error)))
            try:
                contacts = await asset_contacts.bind_contacts(
                    client, config, schema, payload, old, attributes or {}
                )
                asset_contacts.check_policy(contacts, store.settings(operation))
            except ContactError as error:
                report.issues.append(issue("contact_blocked", "@attributes", str(error)))
            try:
                references = await asset_references.bind_references(
                    client, config, schema, payload, old, attributes or {}, asset_id
                )
                asset_references.check_policy(references, store.settings(operation))
            except AssetReferenceError as error:
                report.issues.append(issue("reference_blocked", "@attributes", str(error)))
    report.ready_for_prepare = not report.issues
    return report
