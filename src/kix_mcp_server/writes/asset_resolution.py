"""Offline operator attestation for a rejected asset create; never infers it or retries."""

import os
import time
from contextlib import contextmanager

from kix_mcp_server import workbench_config
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import read_private, save_journal
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.write_plans import NoteResolution, PlanApproval
from kix_mcp_server.write_storage import validate_plan_binding
from kix_mcp_server.writes import asset_store as store


@contextmanager
def _class_lock(p):
    """Marker of this class, or None; a marker of another plan is never touched."""
    key = store.target_key(str(p.target_url), p.operation, p.class_id)
    with store.file_lock(key):
        marker = store.directory() / f"{key}.pending.json"
        if not marker.exists() and not marker.is_symlink():
            yield None
            return
        owner = PlanApproval.model_validate_json(read_private(marker))
        if (owner.plan_id, owner.sha256) != (p.plan_id, fingerprint(p.model_dump(mode="json"))):
            raise KixError("Asset class is locked by another plan; no closure recorded.")
        yield marker


@contextmanager
def _pending_create(plan_id):
    with store.locked_plan(plan_id) as (path, stored):
        p = stored.proposal
        if (
            workbench_config._active is None
            or p.operation != "create_asset"
            or stored.asset_id is not None
            or stored.status not in ("pending", "closed_not_written")
        ):
            raise KixError("Only a pending asset create without an asset ID may be closed.")
        validate_plan_binding(p.local_binding, p.operation)
        with _class_lock(p) as marker:
            # A closed plan with its marker left behind is an interrupted closure.
            if stored.status == "closed_not_written" and marker is None:
                raise KixError("Only a pending asset create without an asset ID may be closed.")
            yield path, stored, marker


def inspect_pending_asset(plan_id):
    with _pending_create(plan_id) as (_, stored, _):
        return stored, fingerprint(stored.proposal.model_dump(mode="json"))


def unresolved(plan_id):
    """Discovery for the helper: None if settled, an error if pending but not closable here."""
    with store.locked_plan(plan_id) as (_, stored):
        status = stored.status
    if status not in ("pending", "closed_not_written"):
        return None
    try:
        return inspect_pending_asset(plan_id)[0]
    except KixError:
        if status == "pending":
            raise
        return None


def close_asset_not_created(plan_id, sha256, evidence):
    evidence = evidence.strip()
    if not evidence.isprintable():
        raise KixError("Expected a printable operator finding without control characters.")
    resolution = NoteResolution(sha256=sha256, recorded_at=int(time.time()), evidence=evidence)
    with _pending_create(plan_id) as (path, stored, marker):
        if fingerprint(stored.proposal.model_dump(mode="json")) != sha256:
            raise KixError("Asset proposal changed after display; no closure recorded.")
        if stored.status == "pending":
            save_journal(
                path,
                stored.model_copy(
                    update={"status": "closed_not_written", "resolution": resolution}
                ),
            )
        if marker is not None:
            # Keep the old lock as evidence under a name that no longer blocks the class.
            closed = marker.name.removesuffix(".pending.json") + f".closed-{plan_id}.json"
            os.replace(marker, marker.with_name(closed))
