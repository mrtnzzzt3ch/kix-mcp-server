"""Single-use status transitions with bound metadata and explicit close side effects."""

import time
import uuid

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.state import TicketStateClient
from kix_mcp_server.local_files import read_private, save_journal
from kix_mcp_server.models.states import StateDefinition, StateReceipt
from kix_mcp_server.models.tickets import TicketDetails
from kix_mcp_server.models.write_plans import (
    PlanApproval,
    StatePreview,
    StateProposal,
    StateTarget,
    StoredTicketPlan,
)
from kix_mcp_server.writes import service
from kix_mcp_server.writes.state_guard import locked_target


def snapshot(ticket: TicketDetails) -> StateTarget:
    return StateTarget(**{key: getattr(ticket, key) for key in StateTarget.model_fields})


def supported(state: StateDefinition) -> None:
    kind = state.type_name.lower()
    if state.valid_id != 1 or not (kind in ("new", "open") or kind.startswith("close")):
        raise KixError("Invalid, waiting or unsupported target state; no state change permitted.")


def settings_for_state_change():
    settings = service.settings_for_writing("set_state")
    if not settings.state_change_enabled:
        raise KixError("Ticket state changes are disabled locally.")
    return settings


async def prepare_state(*, ticket_id: int, state_id: int) -> StatePreview:
    settings = settings_for_state_change()
    if (
        type(ticket_id) is not int
        or ticket_id < 1
        or type(state_id) is not int
        or state_id not in settings.allowed_target_state_ids
    ):
        raise KixError("Expected valid ticket and locally allowed target state IDs.")
    with locked_target(str(settings.base_url), ticket_id):
        async with TicketStateClient(settings) as client:
            target = snapshot(await client.get_ticket(ticket_id))
            if target.ticket_id != ticket_id:
                raise KixError("KIX returned a different target ticket.")
            if target.state_id == state_id:
                raise KixError("Ticket already has the requested state; no change proposed.")
            state = await client.get_state(state_id)
            supported(state)
    from kix_mcp_server.workbench_config import current_binding

    proposal = StateProposal(
        local_binding=current_binding("set_state"),
        operation="set_state",
        plan_id=uuid.uuid4().hex,
        target_url=settings.base_url,
        writer_login=settings.username,
        expires_at=int(time.time()) + 900,
        target=target,
        new_state=state,
        may_unlock=state.type_name.lower().startswith("close"),
    )
    service._check(StoredTicketPlan(proposal=proposal), service.digest(proposal), settings)
    return service.persist_proposal(proposal)


async def set_state(plan_id: str, sha256: str) -> StateReceipt:
    settings = settings_for_state_change()
    with service._locked(plan_id) as (path, stored):
        if not isinstance(stored.proposal, StateProposal):
            raise KixError("This plan is not a ticket state plan.")
        proposal = stored.proposal
        service._check(stored, sha256, settings)
        supported(proposal.new_state)
        approval = PlanApproval.model_validate_json(
            read_private(service.directory() / f"{plan_id}.approval.json")
        )
        if approval.plan_id != plan_id or approval.sha256 != sha256:
            raise KixError("Local operator approval does not match this state plan.")
        if stored.status == "confirmed":
            receipt = stored.state_receipt
            if (
                receipt is None
                or stored.ticket_id != proposal.target.ticket_id
                or (receipt.plan_id, receipt.ticket_id, receipt.previous_state_id, receipt.state_id)
                != (
                    plan_id,
                    proposal.target.ticket_id,
                    proposal.target.state_id,
                    proposal.new_state.state_id,
                )
            ):
                raise KixError("Confirmed state plan has incomplete identifiers.")
            return stored.state_receipt.model_copy(update={"replayed": True})
        if stored.status == "pending":
            raise KixError("State outcome is uncertain; manual review required. No new write sent.")
        with locked_target(str(settings.base_url), proposal.target.ticket_id) as pending:
            async with TicketStateClient(settings) as client:
                before = snapshot(await client.get_ticket(proposal.target.ticket_id))
                state = await client.get_state(proposal.new_state.state_id)
                if before != proposal.target or state != proposal.new_state:
                    raise KixError(
                        "Ticket or status metadata changed since preview; no PATCH sent."
                    )
                service._check(stored, sha256, settings)
                stored = stored.model_copy(
                    update={"status": "pending", "ticket_id": before.ticket_id}
                )
                save_journal(path, stored)
                save_journal(pending, approval)
                await client.set_ticket_state(before.ticket_id, state.state_id)
                after = snapshot(await client.get_ticket(before.ticket_id))
                unchanged = (
                    "ticket_id",
                    "ticket_number",
                    "title",
                    "queue_id",
                    "priority_id",
                    "type_id",
                    "owner_id",
                    "responsible_id",
                )
                if (
                    after.state_id != state.state_id
                    or any(getattr(before, key) != getattr(after, key) for key in unchanged)
                    or (proposal.may_unlock and after.lock_name != "unlock")
                    or (
                        not proposal.may_unlock
                        and (before.lock_id, before.lock_name) != (after.lock_id, after.lock_name)
                    )
                ):
                    raise KixError("State or bound fields not confirmed; outcome uncertain.")
                receipt = StateReceipt(
                    plan_id=plan_id,
                    ticket_id=before.ticket_id,
                    previous_state_id=before.state_id,
                    state_id=state.state_id,
                    lock_id=after.lock_id,
                    lock_name=after.lock_name,
                )
                save_journal(
                    path,
                    stored.model_copy(update={"status": "confirmed", "state_receipt": receipt}),
                )
            pending.unlink()
    return receipt
