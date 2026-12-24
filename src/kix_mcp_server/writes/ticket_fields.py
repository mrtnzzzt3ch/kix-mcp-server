"""Single-use changes of queue, type, priority, owner and responsible on open tickets."""

import time
import uuid

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.ticket_fields import CATALOGS, TicketFieldsClient
from kix_mcp_server.local_files import read_private, save_journal
from kix_mcp_server.models.ticket_fields import (
    FIELDS,
    NOTIFYING,
    FieldChanges,
    FieldsReceipt,
    open_ticket_state,
)
from kix_mcp_server.models.tickets import TicketDetails
from kix_mcp_server.models.write_plans import (
    FieldsPreview,
    FieldsProposal,
    FieldsTarget,
    PlanApproval,
    StoredTicketPlan,
)
from kix_mcp_server.writes import service
from kix_mcp_server.writes.state_guard import locked_target

BOUND = ("ticket_id", "ticket_number", "title", "state_id", "lock_id", "lock_name")


def snapshot(ticket: TicketDetails) -> FieldsTarget:
    return FieldsTarget(**{key: getattr(ticket, key) for key in FieldsTarget.model_fields})


def settings_for_fields():
    settings = service.settings_for_writing("set_fields")
    if not settings.ticket_fields_enabled:
        raise KixError("Ticket field changes are disabled locally.")
    return settings


async def read_changes(client: TicketFieldsClient, wanted: dict[str, int]) -> FieldChanges:
    """Every target must exist and be valid; users must also be valid agents."""
    found = {}
    for name in FIELDS:
        if name not in wanted:
            continue
        if name in CATALOGS:
            found[name] = await client.get_catalog_target(name, wanted[name])
        else:
            found[name] = await client.get_user_target(wanted[name])
            if found[name].is_agent != 1:
                raise KixError("Target user is not an agent; no change proposed or sent.")
        if found[name].valid_id != 1:
            raise KixError("Target value is not valid in KIX; no change proposed or sent.")
    return FieldChanges(**found)


async def read_open_ticket(client: TicketFieldsClient, ticket_id: int):
    target = snapshot(await client.get_ticket(ticket_id))
    return target, await client.get_state(target.state_id)


async def prepare_fields(*, ticket_id: int, **requested: int | None) -> FieldsPreview:
    settings = settings_for_fields()
    wanted = {name: requested.pop(name + "_id", None) for name in FIELDS}
    wanted = {name: value for name, value in wanted.items() if value is not None}
    if (
        requested
        or not wanted
        or type(ticket_id) is not int
        or ticket_id < 1
        or any(
            type(value) is not int or value not in getattr(settings, f"allowed_target_{name}_ids")
            for name, value in wanted.items()
        )
    ):
        raise KixError("Expected a valid ticket ID and at least one locally allowed target ID.")
    if 1 in (wanted.get("owner"), wanted.get("responsible")):
        # The backend forces an unlock for owner 1; never a target, even if allowlisted.
        raise KixError("User 1 is never a target for owner or responsible; no plan created.")
    with locked_target(str(settings.base_url), ticket_id):
        async with TicketFieldsClient(settings) as client:
            target, current = await read_open_ticket(client, ticket_id)
            if not open_ticket_state(current):
                raise KixError(
                    "Closed, waiting, merged or removed tickets are not changed; no plan created."
                )
            wanted = {
                name: value
                for name, value in wanted.items()
                if getattr(target, name + "_id") != value
            }
            if not wanted:
                raise KixError("Ticket already has the requested values; no change proposed.")
            changes = await read_changes(client, wanted)
    from kix_mcp_server.workbench_config import current_binding

    proposal = FieldsProposal(
        local_binding=current_binding("set_fields"),
        operation="set_fields",
        plan_id=uuid.uuid4().hex,
        target_url=settings.base_url,
        writer_login=settings.username,
        expires_at=int(time.time()) + 900,
        target=target,
        current_state=current,
        changes=changes,
        may_notify=bool(NOTIFYING & set(wanted)),
    )
    service._check(StoredTicketPlan(proposal=proposal), service.digest(proposal), settings)
    return service.persist_proposal(proposal)


async def set_fields(plan_id: str, sha256: str) -> FieldsReceipt:
    settings = settings_for_fields()
    with service._locked(plan_id) as (path, stored):
        if not isinstance(stored.proposal, FieldsProposal):
            raise KixError("This plan is not a ticket field plan.")
        proposal = stored.proposal
        wanted = proposal.changes.ids()
        service._check(stored, sha256, settings)
        approval = PlanApproval.model_validate_json(
            read_private(service.directory() / f"{plan_id}.approval.json")
        )
        if approval.plan_id != plan_id or approval.sha256 != sha256:
            raise KixError("Local operator approval does not match this field plan.")
        if stored.status == "confirmed":
            receipt = stored.fields_receipt
            if receipt is None or (receipt.plan_id, receipt.ticket_id, receipt.applied) != (
                plan_id,
                proposal.target.ticket_id,
                wanted,
            ):
                raise KixError("Confirmed field plan has incomplete identifiers.")
            return receipt.model_copy(update={"replayed": True})
        if stored.status == "pending":
            raise KixError("Field outcome is uncertain; manual review required. No new write sent.")
        with locked_target(str(settings.base_url), proposal.target.ticket_id) as pending:
            async with TicketFieldsClient(settings) as client:
                before, current = await read_open_ticket(client, proposal.target.ticket_id)
                if (
                    before != proposal.target
                    or current != proposal.current_state
                    or await read_changes(client, wanted) != proposal.changes
                ):
                    raise KixError(
                        "Ticket or target metadata changed since preview; no PATCH sent."
                    )
                service._check(stored, sha256, settings)
                stored = stored.model_copy(
                    update={"status": "pending", "ticket_id": before.ticket_id}
                )
                save_journal(path, stored)
                save_journal(pending, approval)
                await client.patch_fields(before.ticket_id, wanted)
                after = snapshot(await client.get_ticket(before.ticket_id))
                # The backend sets fields one by one; any deviation may be a partial change.
                if any(getattr(before, key) != getattr(after, key) for key in BOUND) or any(
                    getattr(after, name + "_id") != wanted.get(name, getattr(before, name + "_id"))
                    for name in FIELDS
                ):
                    raise KixError("Field change or bound fields not confirmed; outcome uncertain.")
                receipt = FieldsReceipt(
                    plan_id=plan_id,
                    ticket_id=before.ticket_id,
                    applied=wanted,
                    lock_id=after.lock_id,
                    lock_name=after.lock_name,
                )
                save_journal(
                    path,
                    stored.model_copy(update={"status": "confirmed", "fields_receipt": receipt}),
                )
            pending.unlink()
    return receipt
