"""F1: create or remove exactly one Ticket/ConfigItem link after independent local approval."""

import time
import uuid

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.link_writes import LinkWriteClient, TooManyLinks
from kix_mcp_server.local_files import save_journal
from kix_mcp_server.models.link_writes import (
    ExistingLink,
    LinkEnd,
    LinkPreview,
    LinkProposal,
    LinkReceipt,
    StoredLinkPlan,
)
from kix_mcp_server.writes import link_store as store

SHOWN_PER_END = 20


def _same_pair(link, a: LinkEnd, b: LinkEnd) -> bool:
    ends = {(link.source_object, link.source_id), (link.target_object, link.target_id)}
    return ends == {(a.object_type, a.object_id), (b.object_type, b.object_id)}


def _contains(links, source: LinkEnd, target: LinkEnd, link_type: str) -> bool:
    return any(_same_pair(link, source, target) and link.link_type == link_type for link in links)


async def _duplicate(client, source: LinkEnd, target: LinkEnd, link_type: str) -> bool:
    links = await client.scan_links(source.object_type, source.object_id)
    return _contains(links, source, target, link_type)


async def _neighbours(client, end: str, own: LinkEnd, other: LinkEnd, links):
    """What this end already has of the same kind as the other end, capped."""
    found = []
    me = (own.object_type, own.object_id)
    for link in links:
        source = (link.source_object, link.source_id)
        outgoing = source == me
        kind, peer_id = (link.target_object, link.target_id) if outgoing else source
        if kind == other.object_type:
            found.append((link, "outgoing" if outgoing else "incoming", kind, peer_id))
    entries = []
    for link, direction, kind, peer_id in found[:SHOWN_PER_END]:
        number, name = await client.read_peer(kind, peer_id)
        entries.append(
            ExistingLink(
                end=end,
                link_id=link.link_id,
                link_type=link.link_type,
                direction=direction,
                peer_object=kind,
                peer_id=peer_id,
                peer_number=number,
                peer_name=name,
            )
        )
    return entries, len(found) <= SHOWN_PER_END


def _proposal(operation, config, source, target, link_type, link_id=None) -> LinkProposal:
    from kix_mcp_server.workbench_config import current_binding

    return LinkProposal(
        local_binding=current_binding(operation),
        operation=operation,
        plan_id=uuid.uuid4().hex,
        target_url=str(config.base_url),
        writer_login=config.username,
        expires_at=int(time.time()) + store.TTL_SECONDS,
        source=source,
        target=target,
        link_type=link_type,
        link_id=link_id,
    )


async def prepare_link(
    *, source_object: str, source_id: int, target_object: str, target_id: int, link_type: str
) -> LinkPreview:
    config = store.settings("create_link")
    config.require_type(source_object, target_object, link_type)
    if (source_object, source_id) == (target_object, target_id):
        raise KixError("Self links are not permitted.")
    async with LinkWriteClient(config) as client:
        source = await client.read_end(source_object, source_id)
        target = await client.read_end(target_object, target_id)
        links = await client.scan_links(source.object_type, source.object_id)
        if _contains(links, source, target, link_type):
            raise KixError("An identical link between these objects already exists.")
        existing, complete = await _neighbours(client, "source", source, target, links)
        try:
            links = await client.scan_links(target.object_type, target.object_id)
        except TooManyLinks:
            complete = False
        else:
            more, all_shown = await _neighbours(client, "target", target, source, links)
            existing, complete = existing + more, complete and all_shown
    proposal = _proposal("create_link", config, source, target, link_type)
    store.check(StoredLinkPlan(proposal=proposal), store.digest(proposal), config)
    return store.persist(proposal, existing, complete)


async def prepare_link_removal(*, link_id: int) -> LinkPreview:
    config = store.settings("remove_link")
    async with LinkWriteClient(config) as client:
        link = await client.get_link(link_id)
        config.require_type(link.source_object, link.target_object, link.link_type)
        source = await client.read_end(link.source_object, link.source_id)
        target = await client.read_end(link.target_object, link.target_id)
    proposal = _proposal("remove_link", config, source, target, link.link_type, link.link_id)
    store.check(StoredLinkPlan(proposal=proposal), store.digest(proposal), config)
    return store.persist(proposal)


def _bound(link, proposal: LinkProposal) -> bool:
    return (
        link.source_object,
        link.source_id,
        link.target_object,
        link.target_id,
        link.link_type,
    ) == (
        proposal.source.object_type,
        proposal.source.object_id,
        proposal.target.object_type,
        proposal.target.object_id,
        proposal.link_type,
    )


def _replay(stored: StoredLinkPlan, operation: str) -> LinkReceipt:
    receipt = stored.receipt
    expected = stored.link_id if operation == "create_link" else stored.proposal.link_id
    if receipt is None or (receipt.operation, receipt.plan_id, receipt.link_id) != (
        operation,
        stored.proposal.plan_id,
        expected,
    ):
        raise KixError("Confirmed link plan has incomplete identifiers.")
    return receipt.model_copy(update={"replayed": True})


async def _execute(plan_id: str, sha256: str, operation: str) -> LinkReceipt:
    config = store.settings(operation)
    with store.locked_plan(plan_id) as (path, stored):
        proposal = stored.proposal
        if proposal.operation != operation:
            raise KixError("This plan is not a plan for this link operation.")
        store.check(stored, sha256, config)
        approval = store.read_approval(plan_id, sha256)
        if stored.status == "confirmed":
            return _replay(stored, operation)
        if stored.status == "pending":
            raise KixError("Link outcome is uncertain; manual review required. No new write sent.")
        with store.pair_guard(proposal.target_url, proposal) as pending:
            async with LinkWriteClient(config) as client:
                ends = (proposal.source, proposal.target)
                source, target = [await client.read_end(e.object_type, e.object_id) for e in ends]
                if (source, target) != (proposal.source, proposal.target):
                    raise KixError("Linked objects changed since preview; no write sent.")
                if operation == "create_link":
                    if await _duplicate(client, source, target, proposal.link_type):
                        raise KixError("An identical link now exists; no write sent.")
                else:
                    if not _bound(await client.get_link(proposal.link_id), proposal):
                        raise KixError("Link changed since preview; no DELETE sent.")
                store.check(stored, sha256, config)
                stored = stored.model_copy(update={"status": "pending"})
                save_journal(path, stored)
                save_journal(pending, approval)
                if operation == "create_link":
                    new_id = await client.create_link(source, target, proposal.link_type)
                    stored = stored.model_copy(update={"link_id": new_id})
                    save_journal(path, stored)
                    if not _bound(await client.get_link(new_id), proposal):
                        raise KixError("Created link not confirmed; outcome uncertain.")
                    receipt = LinkReceipt(operation=operation, plan_id=plan_id, link_id=new_id)
                else:
                    await client.delete_link(proposal.link_id)
                    try:
                        await client.get_link(proposal.link_id)
                    except KixHTTPError as error:
                        if error.status_code != 404:
                            raise
                    else:
                        raise KixError("Link still readable after DELETE; outcome uncertain.")
                    receipt = LinkReceipt(
                        operation=operation, plan_id=plan_id, link_id=proposal.link_id
                    )
                save_journal(
                    path, stored.model_copy(update={"status": "confirmed", "receipt": receipt})
                )
            pending.unlink()
    return receipt


async def create_link(plan_id: str, sha256: str) -> LinkReceipt:
    return await _execute(plan_id, sha256, "create_link")


async def remove_link(plan_id: str, sha256: str) -> LinkReceipt:
    return await _execute(plan_id, sha256, "remove_link")
