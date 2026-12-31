"""Independent private asset proposals and local operator approvals; never expose full Data."""

import fcntl
import os
import time
from contextlib import contextmanager
from pathlib import Path

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.asset_config import AssetWriteSettings, AssetWriteSwitch
from kix_mcp_server.local_files import (
    read_private,
    reject_symlinks,
    secure_directory,
)
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.asset_writes import AssetProposal, StoredAssetPlan
from kix_mcp_server.models.write_plans import PlanApproval

DIRECTORY = Path(".kix-mcp-writes/assets")


def directory():
    from kix_mcp_server.write_storage import asset_directory

    return asset_directory(DIRECTORY)


def settings(operation: str) -> AssetWriteSettings:
    from kix_mcp_server import workbench_config

    if workbench_config._active is not None:
        workbench_config.require_operation(operation)
    switch = AssetWriteSwitch()
    if not switch.enabled or not getattr(
        switch, "asset_create_enabled" if operation == "create_asset" else "asset_update_enabled"
    ):
        raise KixError("Asset writing is disabled locally for this operation.")
    return AssetWriteSettings()


def path_for(plan_id: str) -> Path:
    PlanApproval(plan_id=plan_id, sha256="0" * 64)
    return directory() / f"{plan_id}.json"


@contextmanager
def file_lock(key: str):
    secure_directory(directory())
    path = directory() / f"{key}.lock"
    reject_symlinks(path)
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "r+b") as stream:
        read_private(path)
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise KixError("Another local asset operation holds this lock.") from None
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


@contextmanager
def locked_plan(plan_id: str):
    path = path_for(plan_id)
    with file_lock(plan_id):
        stored = StoredAssetPlan.model_validate_json(read_private(path))
        if stored.proposal.plan_id != plan_id:
            raise KixError("Stored asset plan ID does not match.")
        yield path, stored


def target_key(target_url: str, operation: str, target: int) -> str:
    return "target-" + fingerprint([target_url.rstrip("/"), operation, target])


@contextmanager
def target_guard(target_url: str, operation: str, target: int):
    key = target_key(target_url, operation, target)
    with file_lock(key):
        pending = directory() / f"{key}.pending.json"
        if pending.exists() or pending.is_symlink():
            read_private(pending)
            raise KixError("Asset target has an unresolved outcome; manual review required.")
        yield pending


def check(stored: StoredAssetPlan, sha256: str, config: AssetWriteSettings) -> None:
    p = stored.proposal
    if stored.status == "closed_not_written":
        raise KixError("Asset plan was closed by the operator and can never run again.")
    from kix_mcp_server import workbench_config
    from kix_mcp_server.write_storage import validate_plan_binding
    from kix_mcp_server.writes import asset_contacts, asset_references
    from kix_mcp_server.writes.asset_choices import check_policy

    check_policy(p.choice_guard, config)
    asset_contacts.check_policy(p.contact_guard, config)
    asset_references.check_policy(p.reference_guard, config)
    validate_plan_binding(p.local_binding, p.operation)
    if workbench_config._active is None:
        fresh = settings(p.operation)
        if p.cmdb_policy_digest is not None and (
            fresh._cmdb_digest != p.cmdb_policy_digest
            or config._cmdb_digest != p.cmdb_policy_digest
        ):
            raise KixError("Asset plan requires its original CMDB write policy.")
    if (
        fingerprint(p.model_dump(mode="json")) != sha256
        or p.target_url != config.base_url
        or p.writer_login != config.username
    ):
        raise KixError("Asset plan, target or writer binding changed.")
    if (
        config.paths(p.class_id) != p.allowed_fields
        or p.payload.DeplStateID not in config.asset_deployment_state_ids
        or p.payload.InciStateID not in config.asset_incident_state_ids
    ):
        raise KixError("Asset class, fields or status is outside the local allowlists.")
    if stored.status != "confirmed" and p.expires_at <= int(time.time()):
        raise KixError("Asset plan expired; do not retry an uncertain write with another plan.")


def preview(stored: StoredAssetPlan) -> dict:
    p = stored.proposal
    result = dict(
        operation=p.operation,
        plan_id=p.plan_id,
        sha256=fingerprint(p.model_dump(mode="json")),
        target_url=str(p.target_url),
        writer_login=p.writer_login,
        expires_at=p.expires_at,
        class_id=p.class_id,
        asset_id=p.asset_id,
        definition_id=p.definition_id,
        schema_hash=p.schema_hash,
        preserved_data_hash=p.before_data_hash,
        changes=p.changes,
        state=stored.status,
        approval_required=True,
    )
    from kix_mcp_server.writes.asset_choices import preview_changes

    choices = preview_changes(p)
    if choices:
        result["choice_changes"] = choices
    from kix_mcp_server.writes.asset_contacts import preview_changes as contact_changes

    contacts = contact_changes(p)
    if contacts:
        result["contact_changes"] = contacts
    from kix_mcp_server.writes.asset_references import preview_changes as reference_changes

    references = reference_changes(p)
    if references:
        result["reference_changes"] = references
    if p.local_binding is not None:
        result["local_binding"] = p.local_binding.model_dump()
    if p.intake is not None:
        result["intake"] = p.intake.model_dump(mode="json")
    if p.provenance is not None:
        result["provenance"] = p.provenance.model_dump(mode="json")
    return result


def persist(p: AssetProposal) -> dict:
    stored = StoredAssetPlan(proposal=p)
    raw = stored.model_dump_json().encode()
    if len(raw) > 60000:
        raise KixError("Asset plan exceeds the private storage limit.")
    secure_directory(directory())
    fd = os.open(path_for(p.plan_id), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
    return preview(stored)


def inspect_asset_plan(plan_id: str) -> dict:
    with locked_plan(plan_id) as (_, stored):
        return preview(stored)


def approve_asset_plan(plan_id: str, sha256: str) -> dict:
    with locked_plan(plan_id) as (_, stored):
        from kix_mcp_server import workbench_config

        config = (
            workbench_config.policy_settings(stored.proposal.operation)
            if workbench_config._active
            else settings(stored.proposal.operation)
        )
        check(stored, sha256, config)
        if stored.status != "planned":
            raise KixError("Only an unused asset plan can be approved.")
        approval = PlanApproval(plan_id=plan_id, sha256=sha256)
        path = directory() / f"{plan_id}.approval.json"
        reject_symlinks(path)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as out:
            out.write(approval.model_dump_json())
            out.flush()
            os.fsync(out.fileno())
        return preview(stored)
