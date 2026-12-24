"""Local approvals are independent of model-supplied tool arguments."""

import fcntl
import hashlib
import json
import os
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from kix_mcp_server.api.creation import TicketCreateClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import (
    read_private,
    reject_symlinks,
    save_journal,
    secure_directory,
)
from kix_mcp_server.models.creation import CreateArticle, TicketCreatePayload
from kix_mcp_server.models.ticket_fields import NOTIFYING, open_ticket_state
from kix_mcp_server.models.write_plans import (
    FieldsPreview,
    FieldsProposal,
    NotePreview,
    NoteProposal,
    PlanApproval,
    StatePreview,
    StateProposal,
    StoredTicketPlan,
    TicketCreationReceipt,
    TicketPreview,
    TicketProposal,
)
from kix_mcp_server.writes.config import WriteSettings, WriteSwitch

DIRECTORY = Path(".kix-mcp-writes")


def directory():
    from kix_mcp_server.write_storage import ticket_directory

    return ticket_directory(DIRECTORY)


def settings_for_writing(operation="create_ticket") -> WriteSettings:
    from kix_mcp_server import workbench_config

    if workbench_config._active is not None:
        workbench_config.require_operation(operation)
    if not WriteSwitch().enabled:
        raise KixError("MCP ticket writing is disabled locally.")
    return WriteSettings()


def digest(proposal: TicketProposal | NoteProposal | StateProposal | FieldsProposal) -> str:
    raw = json.dumps(proposal.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def _path(plan_id: str) -> Path:
    # Validate here too: the CLI is not protected by MCP's argument validation.
    PlanApproval(plan_id=plan_id, sha256="0" * 64)
    return directory() / f"{plan_id}.json"


@contextmanager
def _locked(plan_id: str):
    path = _path(plan_id)
    secure_directory(directory())
    lock = directory() / f"{plan_id}.lock"
    reject_symlinks(lock)
    descriptor = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "r+b") as stream:
        # Shared private-file checks also reject non-regular or weak existing locks.
        read_private(lock)
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise KixError("This ticket plan is already in use locally.") from None
        try:
            stored = StoredTicketPlan.model_validate_json(read_private(path))
            if stored.proposal.plan_id != plan_id:
                raise KixError("Stored plan ID does not match.")
            yield path, stored
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def _check(stored: StoredTicketPlan, sha256: str, settings: WriteSettings) -> None:
    if stored.status == "closed_not_written":
        raise KixError("This note plan is permanently closed; no approval or execution allowed.")
    proposal = stored.proposal
    from kix_mcp_server.write_storage import validate_plan_binding

    operation = getattr(proposal, "operation", "create_ticket")
    validate_plan_binding(proposal.local_binding, operation)
    if (
        digest(proposal) != sha256
        or proposal.target_url != settings.base_url
        or proposal.writer_login != settings.username
    ):
        raise KixError("Ticket plan, target or writer binding changed.")
    if isinstance(proposal, NoteProposal) and not settings.notes_enabled:
        raise KixError("Internal note writing is disabled locally.")
    payload = proposal.payload if isinstance(proposal, TicketProposal) else proposal.target
    for key in ("queue", "state", "priority", "type"):
        if getattr(payload, key + "_id") not in getattr(settings, "allowed_" + key + "_ids"):
            raise KixError("Ticket assignment is not in the local allowlist.")
    if isinstance(proposal, FieldsProposal):
        if not settings.ticket_fields_enabled:
            raise KixError("Ticket field changes are disabled locally.")
        changed = proposal.changes.ids()
        for name, value in changed.items():
            if value not in getattr(settings, f"allowed_target_{name}_ids"):
                raise KixError("Target value is not in the local allowlist.")
        if proposal.may_notify != bool(NOTIFYING & set(changed)) or not open_ticket_state(
            proposal.current_state
        ):
            raise KixError("Field plan side-effect or state binding is invalid.")
        if stored.status != "confirmed" and proposal.expires_at <= int(time.time()):
            raise KixError("Ticket plan expired; do not retry an uncertain write with a new plan.")
        return
    if isinstance(proposal, StateProposal):
        if not settings.state_change_enabled:
            raise KixError("Ticket state changes are disabled locally.")
        if proposal.new_state.state_id not in settings.allowed_target_state_ids:
            raise KixError("Target state is not in the local allowlist.")
        if proposal.may_unlock != proposal.new_state.type_name.lower().startswith("close"):
            raise KixError("State side-effect binding is invalid.")
        if stored.status != "confirmed" and proposal.expires_at <= int(time.time()):
            raise KixError("Ticket plan expired; do not retry an uncertain write with a new plan.")
        return
    article = proposal.payload if isinstance(proposal, NoteProposal) else payload.articles[0]
    if (
        article.channel_id != settings.note_channel_id
        or article.sender_type_id != settings.agent_sender_type_id
    ):
        raise KixError("Local article channel or sender changed.")
    if stored.status != "confirmed" and proposal.expires_at <= int(time.time()):
        raise KixError("Ticket plan expired; do not retry an uncertain write with a new plan.")


def prepare_ticket(
    *, title: str, body: str, queue_id: int, state_id: int, priority_id: int, type_id: int
) -> TicketPreview:
    settings = settings_for_writing()
    title = title.strip()
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    if (
        not title
        or not title.isprintable()
        or not body.strip()
        or any(ord(char) < 32 and char not in "\n\t" for char in body)
    ):
        raise KixError("Expected a non-empty printable title and plain internal note.")
    payload = TicketCreatePayload(
        title=title,
        queue_id=queue_id,
        state_id=state_id,
        priority_id=priority_id,
        type_id=type_id,
        articles=(
            CreateArticle(
                subject=title,
                body=body,
                content_type="text/plain; charset=utf-8",
                channel_id=settings.note_channel_id,
                sender_type_id=settings.agent_sender_type_id,
                customer_visible=0,
                do_not_send_email=1,
                no_agent_notify=1,
            ),
        ),
    )
    from kix_mcp_server.workbench_config import current_binding

    proposal = TicketProposal(
        local_binding=current_binding("create_ticket"),
        plan_id=uuid.uuid4().hex,
        target_url=settings.base_url,
        writer_login=settings.username,
        expires_at=int(time.time()) + 900,
        payload=payload,
    )
    stored = StoredTicketPlan(proposal=proposal)
    _check(stored, digest(proposal), settings)
    return persist_proposal(proposal)


def preview_of(
    stored: StoredTicketPlan,
) -> TicketPreview | NotePreview | StatePreview | FieldsPreview:
    cls = (
        FieldsPreview
        if isinstance(stored.proposal, FieldsProposal)
        else StatePreview
        if isinstance(stored.proposal, StateProposal)
        else NotePreview
        if isinstance(stored.proposal, NoteProposal)
        else TicketPreview
    )
    return cls(**stored.proposal.model_dump(), sha256=digest(stored.proposal), state=stored.status)


def persist_proposal(
    proposal: TicketProposal | NoteProposal | StateProposal | FieldsProposal,
) -> TicketPreview | NotePreview | StatePreview | FieldsPreview:
    stored = StoredTicketPlan(proposal=proposal)
    secure_directory(directory())
    path = _path(proposal.plan_id)
    # UUID name must never replace an existing plan.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "w") as output:
        output.write(stored.model_dump_json())
        output.flush()
        os.fsync(output.fileno())
    return preview_of(stored)


def inspect_plan(plan_id: str) -> TicketPreview | NotePreview | StatePreview | FieldsPreview:
    # Inspection is available even after opt-in is disabled or a plan expires.
    with _locked(plan_id) as (_, stored):
        return preview_of(stored)


def approve_plan(
    plan_id: str, sha256: str
) -> TicketPreview | NotePreview | StatePreview | FieldsPreview:
    from kix_mcp_server import workbench_config

    with _locked(plan_id) as (_, stored):
        operation = getattr(stored.proposal, "operation", "create_ticket")
        settings = (
            workbench_config.policy_settings(operation)
            if workbench_config._active
            else settings_for_writing()
        )
        _check(stored, sha256, settings)
        if stored.status != "planned":
            raise KixError("Only an unused ticket plan can be approved.")
        approval = PlanApproval(plan_id=plan_id, sha256=sha256)
        path = directory() / f"{plan_id}.approval.json"
        reject_symlinks(path)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "w") as output:
            output.write(approval.model_dump_json())
            output.flush()
            os.fsync(output.fileno())
        return preview_of(stored)


async def create_ticket(plan_id: str, sha256: str) -> TicketCreationReceipt:
    settings = settings_for_writing()
    with _locked(plan_id) as (path, stored):
        if not isinstance(stored.proposal, TicketProposal):
            raise KixError("This plan is not a ticket creation plan.")
        _check(stored, sha256, settings)
        approval = PlanApproval.model_validate_json(
            read_private(directory() / f"{plan_id}.approval.json")
        )
        if approval.plan_id != plan_id or approval.sha256 != sha256:
            raise KixError("Local operator approval does not match this ticket plan.")
        if stored.status == "confirmed":
            if stored.ticket_id is None:
                raise KixError("Confirmed plan has no ticket ID.")
            return TicketCreationReceipt(plan_id=plan_id, ticket_id=stored.ticket_id, replayed=True)
        if stored.status == "pending":
            raise KixError(
                "Ticket creation is uncertain; manual review required. No new write sent."
            )
        async with TicketCreateClient(settings) as client:
            _check(stored, sha256, settings)
            stored = stored.model_copy(update={"status": "pending"})
            save_journal(path, stored)
            ticket_id = await client.create_ticket(stored.proposal.payload)
            stored = stored.model_copy(update={"ticket_id": ticket_id})
            save_journal(path, stored)
            if not await client.verify_created_ticket(ticket_id, stored.proposal.payload):
                raise KixError("Ticket or article verification failed; outcome is uncertain.")
            stored = stored.model_copy(update={"status": "confirmed"})
            save_journal(path, stored)
    return TicketCreationReceipt(plan_id=plan_id, ticket_id=ticket_id)
