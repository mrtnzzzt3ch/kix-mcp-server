"""Append-only internal notes with a bound existing-ticket snapshot."""

import time
import uuid

from kix_mcp_server.api.creation import TicketCreateClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import read_private, save_journal
from kix_mcp_server.models.creation import CreateArticle
from kix_mcp_server.models.tickets import TicketDetails
from kix_mcp_server.models.write_plans import (
    NotePreview,
    NoteProposal,
    NoteReceipt,
    NoteTarget,
    PlanApproval,
)
from kix_mcp_server.writes import service


def snapshot(ticket: TicketDetails) -> NoteTarget:
    return NoteTarget(**{key: getattr(ticket, key) for key in NoteTarget.model_fields})


async def prepare_note(*, ticket_id: int, subject: str, body: str) -> NotePreview:
    settings = service.settings_for_writing("add_note")
    if not settings.notes_enabled:
        raise KixError("Internal note writing is disabled locally.")
    subject = subject.strip()
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    if (
        not subject
        or not subject.isprintable()
        or not body.strip()
        or any(ord(char) < 32 and char not in "\n\t" for char in body)
    ):
        raise KixError("Expected non-empty plain subject and internal note text.")
    payload = CreateArticle(
        subject=subject,
        body=body,
        content_type="text/plain; charset=utf-8",
        channel_id=settings.note_channel_id,
        sender_type_id=settings.agent_sender_type_id,
        customer_visible=0,
        do_not_send_email=1,
        no_agent_notify=1,
    )
    async with TicketCreateClient(settings) as client:
        target = snapshot(await client.get_ticket(ticket_id))
    from kix_mcp_server.workbench_config import current_binding

    proposal = NoteProposal(
        local_binding=current_binding("add_note"),
        operation="add_note",
        plan_id=uuid.uuid4().hex,
        target_url=settings.base_url,
        writer_login=settings.username,
        expires_at=int(time.time()) + 900,
        target=target,
        payload=payload,
    )
    service._check(service.StoredTicketPlan(proposal=proposal), service.digest(proposal), settings)
    return service.persist_proposal(proposal)


async def add_note(plan_id: str, sha256: str) -> NoteReceipt:
    settings = service.settings_for_writing("add_note")
    with service._locked(plan_id) as (path, stored):
        if not isinstance(stored.proposal, NoteProposal):
            raise KixError("This plan is not an internal note plan.")
        service._check(stored, sha256, settings)
        approval = PlanApproval.model_validate_json(
            read_private(service.directory() / f"{plan_id}.approval.json")
        )
        if approval.plan_id != plan_id or approval.sha256 != sha256:
            raise KixError("Local operator approval does not match this note plan.")
        target = stored.proposal.target
        if stored.status == "confirmed":
            if stored.article_id is None or stored.ticket_id != target.ticket_id:
                raise KixError("Confirmed note plan has incomplete identifiers.")
            return NoteReceipt(
                plan_id=plan_id,
                ticket_id=target.ticket_id,
                article_id=stored.article_id,
                replayed=True,
            )
        if stored.status == "pending":
            raise KixError("Note outcome is uncertain; manual review required. No new write sent.")
        async with TicketCreateClient(settings) as client:
            current = snapshot(await client.get_ticket(target.ticket_id))
            if current != target:
                raise KixError("Target ticket changed since preview; no note added.")
            service._check(stored, sha256, settings)
            stored = stored.model_copy(update={"status": "pending", "ticket_id": target.ticket_id})
            save_journal(path, stored)
            article_id = await client.add_internal_note(target.ticket_id, stored.proposal.payload)
            stored = stored.model_copy(update={"article_id": article_id})
            save_journal(path, stored)
            if not await client.verify_internal_note(
                target.ticket_id, article_id, stored.proposal.payload
            ):
                raise KixError("Internal note verification failed; outcome is uncertain.")
            save_journal(path, stored.model_copy(update={"status": "confirmed"}))
    return NoteReceipt(plan_id=plan_id, ticket_id=target.ticket_id, article_id=article_id)
