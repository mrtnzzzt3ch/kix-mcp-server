"""Durability and no-repeat behavior with a synthetic in-memory writer."""

from types import SimpleNamespace

import pytest
from test_seed_plan import ARGS

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.seed.journal import locked_journal
from kix_mcp_server.seed.plan import build_plan
from kix_mcp_server.seed.runner import apply_plan


class Writer:
    def __init__(self):
        self.created = []
        self.existing = {}
        self.fail = None
        self.verify = True

    async def find_seed_matches(self, item):
        return [SimpleNamespace(ticket_id=i) for i in self.existing.get(item.ordinal, [])]

    async def create_seed_ticket(self, item):
        self.created.append(item.ordinal)
        self.existing[item.ordinal] = [item.ordinal + 100]
        if item.ordinal == self.fail:
            raise KixError("KIX request timed out.")
        return item.ordinal + 100

    async def verify_seed_ticket(self, ticket_id, item):
        return self.verify


async def test_success_and_restart_never_recreate(tmp_path):
    plan, writer = build_plan(**ARGS), Writer()
    first = await apply_plan(plan, writer, tmp_path / "journal")
    second = await apply_plan(plan, writer, tmp_path / "journal")
    assert first.confirmed == (101, 102, 103) and first.error is None
    assert second.skipped == (101, 102, 103) and writer.created == [1, 2, 3]


async def test_partial_failure_is_durable_and_can_be_reconciled(tmp_path):
    plan, writer = build_plan(**ARGS), Writer()
    writer.fail = 2
    first = await apply_plan(plan, writer, tmp_path / "journal")
    assert first.confirmed == (101,) and first.uncertain_ordinal == 2
    assert writer.created == [1, 2]
    writer.fail = None
    second = await apply_plan(plan, writer, tmp_path / "journal")
    assert second.confirmed == (102, 103) and second.skipped == (101,)
    assert writer.created == [1, 2, 3]


@pytest.mark.parametrize("matches", [[], [102, 103]])
async def test_uncertain_result_without_unique_match_blocks_all_posts(tmp_path, matches):
    plan, writer = build_plan(**ARGS), Writer()
    writer.fail = 2
    await apply_plan(plan, writer, tmp_path / "journal")
    writer.existing[2] = matches
    result = await apply_plan(plan, writer, tmp_path / "journal")
    assert result.uncertain_ordinal == 2 and result.error
    assert writer.created == [1, 2]


async def test_unjournaled_collision_is_not_adopted(tmp_path):
    writer = Writer()
    writer.existing[1] = [101]
    result = await apply_plan(build_plan(**ARGS), writer, tmp_path / "journal")
    assert result.error and writer.created == []


async def test_changed_verified_ticket_aborts(tmp_path):
    plan, writer = build_plan(**ARGS), Writer()
    await apply_plan(plan, writer, tmp_path / "journal")
    writer.verify = False
    result = await apply_plan(plan, writer, tmp_path / "journal")
    assert result.error and writer.created == [1, 2, 3]


def test_exclusive_lock_and_digest_binding(tmp_path):
    plan = build_plan(**ARGS)
    directory = tmp_path / "journal"
    with locked_journal(directory, plan):
        with pytest.raises(KixError):
            with locked_journal(directory, plan):
                pass
    with pytest.raises(KixError):
        with locked_journal(directory, build_plan(**(ARGS | {"queue_id": 9}))):
            pass
    assert directory.stat().st_mode & 0o777 == 0o700
    assert (directory / "pilot.json").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("kind", ["directory", "journal", "lock"])
def test_symlinks_are_rejected(tmp_path, kind):
    plan = build_plan(**ARGS)
    directory = tmp_path / "journal"
    if kind == "directory":
        directory.symlink_to(tmp_path, target_is_directory=True)
    else:
        directory.mkdir(mode=0o700)
        (directory / ("pilot.json" if kind == "journal" else "pilot.lock")).symlink_to(
            tmp_path / "elsewhere"
        )
    with pytest.raises(KixError):
        with locked_journal(directory, plan):
            pass


async def test_failure_to_persist_pending_prevents_post(tmp_path, monkeypatch):
    from kix_mcp_server.seed import journal

    original = journal.save_journal
    calls = 0

    def failing(path, value):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("synthetic-secret")
        original(path, value)

    monkeypatch.setattr(journal, "save_journal", failing)
    writer = Writer()
    result = await apply_plan(build_plan(**ARGS), writer, tmp_path / "journal")
    assert result.error and not writer.created
    assert "synthetic-secret" not in result.error


def test_private_file_and_directory_limits(tmp_path):
    from kix_mcp_server.seed.journal import read_private, secure_directory

    directory = tmp_path / "weak"
    directory.mkdir(mode=0o755)
    with pytest.raises(KixError):
        secure_directory(directory)
    source = tmp_path / "weak.json"
    source.write_text("x")
    source.chmod(0o644)
    with pytest.raises(KixError):
        read_private(source)
    source.chmod(0o600)
    with pytest.raises(KixError):
        read_private(source, max_bytes=0)


def test_invalid_lock_and_journal_are_rejected(tmp_path):
    plan = build_plan(**ARGS)
    directory = tmp_path / "journal"
    directory.mkdir(mode=0o700)
    lock = directory / "pilot.lock"
    lock.write_text("")
    lock.chmod(0o644)
    with pytest.raises(KixError):
        with locked_journal(directory, plan):
            pass
    lock.chmod(0o600)
    source = directory / "pilot.json"
    source.write_text("not-json")
    source.chmod(0o600)
    with pytest.raises(KixError):
        with locked_journal(directory, plan):
            pass


async def test_new_partial_article_never_becomes_confirmed(tmp_path):
    writer = Writer()
    writer.verify = False
    result = await apply_plan(build_plan(**ARGS), writer, tmp_path / "journal")
    assert result.uncertain_ordinal == 1 and result.error and writer.created == [1]


def test_temporary_file_setup_failure_is_propagated(tmp_path, monkeypatch):
    from kix_mcp_server.seed import journal

    def failing(*args, **kwargs):
        raise OSError("synthetic")

    monkeypatch.setattr(journal.tempfile, "NamedTemporaryFile", failing)
    with pytest.raises(OSError):
        journal.save_journal(tmp_path / "x", journal.SeedJournal(plan_digest="0" * 64))


def test_journal_cannot_skip_ordinals_or_continue_after_pending(tmp_path):
    from kix_mcp_server.seed.journal import JournalEntry, SeedJournal, save_journal
    from kix_mcp_server.seed.plan import plan_digest

    plan = build_plan(**ARGS)
    directory = tmp_path / "journal"
    directory.mkdir(mode=0o700)
    for entries in [
        {"3": JournalEntry(status="confirmed", ticket_id=103)},
        {"1": JournalEntry(status="pending"), "2": JournalEntry(status="confirmed", ticket_id=102)},
    ]:
        save_journal(
            directory / "pilot.json", SeedJournal(plan_digest=plan_digest(plan), entries=entries)
        )
        with pytest.raises(KixError):
            with locked_journal(directory, plan):
                pass
