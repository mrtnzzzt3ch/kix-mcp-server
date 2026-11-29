"""A local operator finding closes a pending note without retrying or erasing it."""

import json

import pytest
from test_internal_notes import ARGS
from test_internal_notes import notes as notes_fixture
from test_workbench_review import tty
from test_workbench_storage import configured

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import save_journal
from kix_mcp_server.workbench_review import run_review
from kix_mcp_server.writes import notes as ops
from kix_mcp_server.writes import service

notes = notes_fixture
EVIDENCE = "Administrator checked all articles of SYN-5: only original article, no test note."


async def pending(notes, tmp_path, monkeypatch):
    configured(tmp_path, monkeypatch)
    preview = await ops.prepare_note(**ARGS)
    service.approve_plan(preview.plan_id, preview.sha256)
    notes["post_status"] = 403
    with pytest.raises(KixError):
        await ops.add_note(preview.plan_id, preview.sha256)
    return preview


async def test_close_pending_retains_payload_approval_and_blocks_execution(
    notes, tmp_path, monkeypatch
):
    from kix_mcp_server.writes.note_resolution import close_not_written

    p = await pending(notes, tmp_path, monkeypatch)
    path = service.directory() / f"{p.plan_id}.json"
    original = json.loads(path.read_text())
    approval = (service.directory() / f"{p.plan_id}.approval.json").read_bytes()
    count = len(notes["requests"])
    close_not_written(p.plan_id, p.sha256, EVIDENCE)
    stored = json.loads(path.read_text())
    assert stored["status"] == "closed_not_written"
    assert stored["proposal"] == original["proposal"]
    assert stored["note_resolution"]["evidence"] == EVIDENCE
    assert stored["note_resolution"]["sha256"] == p.sha256
    assert stored["note_resolution"]["recorded_at"] > 0
    assert (service.directory() / f"{p.plan_id}.approval.json").read_bytes() == approval
    assert service.inspect_plan(p.plan_id).state == "closed_not_written"
    for action in (lambda: service.approve_plan(p.plan_id, p.sha256),):
        with pytest.raises(KixError, match="closed"):
            action()
    with pytest.raises(KixError, match="closed"):
        await ops.add_note(p.plan_id, p.sha256)
    with pytest.raises(KixError):
        close_not_written(p.plan_id, p.sha256, EVIDENCE)
    assert len(notes["requests"]) == count


@pytest.mark.parametrize(
    "evidence", ["", " ", "too short", "x" * 4001, "valid length but\x1b control text"]
)
async def test_bad_evidence_preserves_pending(notes, tmp_path, monkeypatch, evidence):
    from kix_mcp_server.writes.note_resolution import close_not_written

    p = await pending(notes, tmp_path, monkeypatch)
    with pytest.raises((KixError, ValueError)):
        close_not_written(p.plan_id, p.sha256, evidence)
    assert service.inspect_plan(p.plan_id).state == "pending"


@pytest.mark.parametrize("change", ["digest", "article", "planned", "profile", "legacy", "expired"])
async def test_resolution_boundaries(notes, tmp_path, monkeypatch, change):
    from kix_mcp_server import workbench_config
    from kix_mcp_server.writes.note_resolution import close_not_written

    p = await pending(notes, tmp_path, monkeypatch)
    digest = p.sha256
    with service._locked(p.plan_id) as (path, stored):
        if change == "article":
            stored = stored.model_copy(update={"article_id": 9})
        if change == "planned":
            stored = stored.model_copy(update={"status": "planned"})
        if change == "expired":
            stored = stored.model_copy(
                update={"proposal": stored.proposal.model_copy(update={"expires_at": 1})}
            )
            digest = service.digest(stored.proposal)
        save_journal(path, stored)
    if change == "digest":
        digest = "0" * 64
    if change == "profile":
        profile = workbench_config._active.profile_path
        profile.write_text(profile.read_text().replace("General.Vendor", "General.Model"))
    if change == "legacy":
        monkeypatch.setattr(service, "DIRECTORY", service.directory())
        monkeypatch.setattr(workbench_config, "_active", None)
    if change == "expired":
        close_not_written(p.plan_id, digest, EVIDENCE)
        assert service.inspect_plan(p.plan_id).state == "closed_not_written"
    else:
        with pytest.raises(KixError):
            close_not_written(p.plan_id, digest, EVIDENCE)


@pytest.mark.parametrize("decision", ["ja", "nein", None])
async def test_terminal_closure(notes, tmp_path, monkeypatch, decision, capsys):
    p = await pending(notes, tmp_path, monkeypatch)
    answers = ["3", p.plan_id, EVIDENCE]
    if decision:
        answers.append(decision)
    tty(monkeypatch, answers)
    assert run_review([]) == (0 if decision == "ja" else 1)
    assert service.inspect_plan(p.plan_id).state == (
        "closed_not_written" if decision == "ja" else "pending"
    )
    output = capsys.readouterr().out
    assert p.sha256 in output and "Synthetic internal text" in output


@pytest.mark.parametrize("kind", ["ticket_id", "ticket_create"])
async def test_wrong_target_or_operation(notes, tmp_path, monkeypatch, kind):
    from test_mcp_creation import ARGS as CREATE_ARGS

    from kix_mcp_server.writes.note_resolution import close_not_written, inspect_pending_note

    p = await pending(notes, tmp_path, monkeypatch)
    if kind == "ticket_id":
        with service._locked(p.plan_id) as (path, stored):
            save_journal(path, stored.model_copy(update={"ticket_id": 99}))
    else:
        p = service.prepare_ticket(**CREATE_ARGS)
    for action in (
        lambda: inspect_pending_note(p.plan_id),
        lambda: close_not_written(p.plan_id, p.sha256, EVIDENCE),
    ):
        with pytest.raises(KixError):
            action()


async def test_terminal_tampering_after_display_blocks_closure(notes, tmp_path, monkeypatch):
    p = await pending(notes, tmp_path, monkeypatch)
    iterator = iter(["3", p.plan_id, EVIDENCE, "ja"])
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)

    def answer(prompt):
        value = next(iterator)
        if value == "ja":
            with service._locked(p.plan_id) as (path, stored):
                payload = stored.proposal.payload.model_copy(update={"body": "Different note"})
                proposal = stored.proposal.model_copy(update={"payload": payload})
                save_journal(path, stored.model_copy(update={"proposal": proposal}))
        return value

    monkeypatch.setattr("builtins.input", answer)
    assert run_review([]) == 2
    assert service.inspect_plan(p.plan_id).state == "pending"
