"""Serial Apply; every potentially sent write is journaled and never blindly repeated."""

from contextlib import nullcontext
from pathlib import Path

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.seed import SeedWriter
from kix_mcp_server.models.seed import SeedPlan, SeedResult
from kix_mcp_server.seed import journal as storage


async def apply_plan(
    plan: SeedPlan,
    writer: SeedWriter,
    journal_dir: Path,
    *,
    _locked: tuple[Path, storage.SeedJournal] | None = None,
) -> SeedResult:
    confirmed, skipped = [], []
    uncertain = None
    try:
        context = (
            storage.locked_journal(journal_dir, plan) if _locked is None else nullcontext(_locked)
        )
        with context as (path, journal):
            for item in plan.items:
                key = str(item.ordinal)
                entry = journal.entries.get(key)
                if entry is not None:
                    uncertain = item.ordinal
                    if entry.status == "confirmed":
                        if not await writer.verify_seed_ticket(entry.ticket_id, item):
                            raise KixError("A previously confirmed seed ticket no longer matches.")
                        skipped.append(entry.ticket_id)
                        uncertain = None
                        continue
                    matches = await writer.find_seed_matches(item)
                    if len(matches) != 1 or (
                        entry.ticket_id is not None and entry.ticket_id != matches[0].ticket_id
                    ):
                        raise KixError(
                            "Uncertain creation cannot be uniquely reconciled; no writes sent."
                        )
                    ticket_id = matches[0].ticket_id
                else:
                    if await writer.find_seed_matches(item):
                        raise KixError(
                            "Unjournaled seed marker already exists; no adoption or overwrite."
                        )
                    journal.entries[key] = storage.JournalEntry(status="pending")
                    storage.save_journal(path, journal)
                    uncertain = item.ordinal
                    ticket_id = await writer.create_seed_ticket(item)
                    journal.entries[key] = storage.JournalEntry(
                        status="pending", ticket_id=ticket_id
                    )
                    storage.save_journal(path, journal)
                if not await writer.verify_seed_ticket(ticket_id, item):
                    raise KixError("Seed ticket or article is incomplete; manual review required.")
                journal.entries[key] = storage.JournalEntry(status="confirmed", ticket_id=ticket_id)
                storage.save_journal(path, journal)
                confirmed.append(ticket_id)
                uncertain = None
    except KixError as exc:
        return SeedResult(
            confirmed=tuple(confirmed),
            skipped=tuple(skipped),
            uncertain_ordinal=uncertain,
            error=str(exc),
        )
    except OSError:
        return SeedResult(
            confirmed=tuple(confirmed),
            skipped=tuple(skipped),
            uncertain_ordinal=uncertain,
            error="Seed journal I/O failed; no automatic retry.",
        )
    return SeedResult(confirmed=tuple(confirmed), skipped=tuple(skipped))
