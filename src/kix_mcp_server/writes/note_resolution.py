"""Offline operator attestation; never infer non-delivery or retry a request."""

import time

from kix_mcp_server import workbench_config
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import save_journal
from kix_mcp_server.models.write_plans import NoteProposal, NoteResolution
from kix_mcp_server.write_storage import validate_plan_binding
from kix_mcp_server.writes import service


def _validate(stored):
    p = stored.proposal
    if workbench_config._active is None or not isinstance(p, NoteProposal):
        raise KixError("Only a bound workbench note may be closed here.")
    validate_plan_binding(p.local_binding, "add_note")
    if stored.status != "pending" or stored.article_id is not None:
        raise KixError("Only pending notes without an article ID may be closed as not written.")
    if stored.ticket_id != p.target.ticket_id:
        raise KixError("Pending note target does not match the proposal.")


def inspect_pending_note(plan_id):
    with service._locked(plan_id) as (_, stored):
        _validate(stored)
        return service.preview_of(stored)


def close_not_written(plan_id, sha256, evidence):
    evidence = evidence.strip()
    if not evidence.isprintable():
        raise KixError("Expected a printable operator finding without control characters.")
    resolution = NoteResolution(sha256=sha256, recorded_at=int(time.time()), evidence=evidence)
    with service._locked(plan_id) as (path, stored):
        _validate(stored)
        if service.digest(stored.proposal) != sha256:
            raise KixError("Note proposal changed after display; no closure recorded.")
        save_journal(
            path,
            stored.model_copy(
                update={"status": "closed_not_written", "note_resolution": resolution}
            ),
        )
