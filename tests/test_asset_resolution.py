"""A local operator finding closes a rejected asset create and frees only its own class lock."""

import json

import pytest
from test_asset_details import FIELDS
from test_asset_writes import CREATE, UPDATE
from test_asset_writes import asset_write as asset_write_fixture
from test_internal_notes import notes as notes_fixture
from test_workbench_review import tty
from test_workbench_storage import configured, policy

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import save_journal
from kix_mcp_server.models.write_plans import NoteResolution, PlanApproval
from kix_mcp_server.workbench_review import run_review
from kix_mcp_server.writes import asset_ops
from kix_mcp_server.writes import asset_store as store
from kix_mcp_server.writes.asset_resolution import (
    close_asset_not_created,
    inspect_pending_asset,
    unresolved,
)

asset_write = asset_write_fixture
notes = notes_fixture
EVIDENCE = "Administrator searched the class with full read access: no asset of that name."


def workbench(tmp_path, monkeypatch):
    data = policy()
    data["asset"]["fields"] = {"4": FIELDS}
    return configured(tmp_path, monkeypatch, data=data)


async def rejected(state, operation="create_asset"):
    """One approved plan whose POST is refused, leaving the plan and the target pending."""
    if operation == "create_asset":
        preview = await asset_ops.prepare_asset(**CREATE)
    else:
        preview = await asset_ops.prepare_update(**UPDATE)
    store.approve_asset_plan(preview["plan_id"], preview["sha256"])
    state["post_status"] = 403
    with pytest.raises(KixError):
        await asset_ops.execute_asset(preview["plan_id"], preview["sha256"], operation)
    state["post_status"] = 201
    return preview


def stored_plan(preview):
    return json.loads((store.directory() / f"{preview['plan_id']}.json").read_text())


def markers(suffix="pending.json"):
    return sorted(store.directory().glob(f"target-*{suffix}"))


async def test_close_frees_the_class_and_keeps_all_evidence(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    with pytest.raises(KixError, match="unresolved"):
        await asset_ops.prepare_asset(**CREATE)
    before, marker = stored_plan(p), markers()[0].read_bytes()
    approval = store.directory() / f"{p['plan_id']}.approval.json"
    approved, count = approval.read_bytes(), len(asset_write["requests"])

    close_asset_not_created(p["plan_id"], p["sha256"], f" {EVIDENCE} ")

    after = stored_plan(p)
    assert after["status"] == "closed_not_written"
    assert after["proposal"] == before["proposal"]
    assert after["resolution"]["evidence"] == EVIDENCE
    assert after["resolution"]["sha256"] == p["sha256"]
    assert after["resolution"]["recorded_at"] > 0
    assert approval.read_bytes() == approved
    assert not markers()
    kept = markers(f"closed-{p['plan_id']}.json")
    assert [item.read_bytes() for item in kept] == [marker]
    assert store.inspect_asset_plan(p["plan_id"])["state"] == "closed_not_written"
    assert len(asset_write["requests"]) == count

    fresh = await asset_ops.prepare_asset(**CREATE)
    assert fresh["plan_id"] != p["plan_id"]
    store.approve_asset_plan(fresh["plan_id"], fresh["sha256"])
    receipt = await asset_ops.execute_asset(fresh["plan_id"], fresh["sha256"], "create_asset")
    assert receipt.asset_id == 2


async def test_closed_plan_never_runs_or_gets_approved_again(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    close_asset_not_created(p["plan_id"], p["sha256"], EVIDENCE)
    count = len(asset_write["requests"])
    with pytest.raises(KixError, match="closed"):
        await asset_ops.execute_asset(p["plan_id"], p["sha256"], "create_asset")
    with pytest.raises(KixError, match="closed"):
        store.approve_asset_plan(p["plan_id"], p["sha256"])
    with pytest.raises(KixError, match="pending asset"):
        close_asset_not_created(p["plan_id"], p["sha256"], EVIDENCE)
    assert len(asset_write["requests"]) == count


@pytest.mark.parametrize(
    "evidence", ["", " ", "too short", "x" * 4001, "valid length but\x1b control text"]
)
async def test_bad_evidence_keeps_the_lock(asset_write, tmp_path, monkeypatch, evidence):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    with pytest.raises((KixError, ValueError)):
        close_asset_not_created(p["plan_id"], p["sha256"], evidence)
    assert stored_plan(p)["status"] == "pending" and len(markers()) == 1


@pytest.mark.parametrize("change", ["digest", "asset_id", "planned", "profile", "legacy"])
async def test_refused_closures_keep_the_lock(asset_write, tmp_path, monkeypatch, change):
    from kix_mcp_server import workbench_config

    _, profile = workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    folder, digest = store.directory(), p["sha256"]
    update = {"asset_id": {"asset_id": 9}, "planned": {"status": "planned"}}.get(change)
    if update:
        with store.locked_plan(p["plan_id"]) as (path, stored):
            save_journal(path, stored.model_copy(update=update))
    if change == "digest":
        digest = "0" * 64
    if change == "profile":
        profile.write_text(profile.read_text().replace("[16]", "[16, 17]"))
    if change == "legacy":
        monkeypatch.setattr(store, "DIRECTORY", folder)
        monkeypatch.setattr(workbench_config, "_active", None)
    expected = stored_plan(p)
    with pytest.raises(KixError):
        close_asset_not_created(p["plan_id"], digest, EVIDENCE)
    assert stored_plan(p) == expected
    assert len(list(folder.glob("target-*.pending.json"))) == 1


async def test_expired_plan_can_still_be_closed(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    monkeypatch.setattr("time.time", lambda: p["expires_at"] + 86400)
    close_asset_not_created(p["plan_id"], p["sha256"], EVIDENCE)
    assert stored_plan(p)["status"] == "closed_not_written"


async def test_rejected_update_stays_locked(asset_write, tmp_path, monkeypatch, capsys):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write, "update_asset")
    for action in (
        lambda: unresolved(p["plan_id"]),
        lambda: inspect_pending_asset(p["plan_id"]),
        lambda: close_asset_not_created(p["plan_id"], p["sha256"], EVIDENCE),
    ):
        with pytest.raises(KixError, match="pending asset"):
            action()
    tty(monkeypatch, ["3", ""])
    assert run_review([]) == 1
    assert "Übersprungen: 1" in capsys.readouterr().out
    assert len(markers()) == 1


async def test_foreign_marker_is_never_released(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    save_journal(markers()[0], PlanApproval(plan_id="a" * 32, sha256="b" * 64))
    with pytest.raises(KixError, match="another plan"):
        close_asset_not_created(p["plan_id"], p["sha256"], EVIDENCE)
    assert stored_plan(p)["status"] == "pending" and len(markers()) == 1


async def test_missing_marker_still_records_the_finding(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    markers()[0].unlink()
    close_asset_not_created(p["plan_id"], p["sha256"], EVIDENCE)
    assert stored_plan(p)["status"] == "closed_not_written"
    assert not markers("json")


async def test_interrupted_closure_can_be_completed(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    # State after a crash between the journal and the marker.
    with store.locked_plan(p["plan_id"]) as (path, stored):
        finding = NoteResolution(sha256=p["sha256"], recorded_at=5, evidence=EVIDENCE)
        update = {"status": "closed_not_written", "resolution": finding}
        save_journal(path, stored.model_copy(update=update))
    assert unresolved(p["plan_id"]) is not None
    close_asset_not_created(p["plan_id"], p["sha256"], "Second finding, must not replace first.")
    assert stored_plan(p)["resolution"] == finding.model_dump()
    assert not markers()
    assert unresolved(p["plan_id"]) is None


async def test_unclosed_plans_serialize_as_before(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    assert "resolution" not in stored_plan(await rejected(asset_write))


@pytest.mark.parametrize("decision", ["ja", "nein", "", None])
async def test_helper_finds_and_closes_without_a_plan_id(
    asset_write, tmp_path, monkeypatch, capsys, decision
):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    tty(monkeypatch, ["3", EVIDENCE] + ([] if decision is None else [decision]))
    assert run_review([]) == (0 if decision == "ja" else 1)
    closed = decision == "ja"
    assert stored_plan(p)["status"] == ("closed_not_written" if closed else "pending")
    assert len(markers()) == (0 if closed else 1)
    output = capsys.readouterr().out
    assert p["sha256"] in output and CREATE["name"] in output
    assert "Klasse 4" in output


async def test_helper_blocks_tampering_after_display(asset_write, tmp_path, monkeypatch):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    answers = iter(["3", EVIDENCE, "ja"])
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)

    def answer(_):
        value = next(answers)
        if value == "ja":
            with store.locked_plan(p["plan_id"]) as (path, stored):
                payload = stored.proposal.payload.model_copy(update={"Name": "Other"})
                proposal = stored.proposal.model_copy(update={"payload": payload})
                save_journal(path, stored.model_copy(update={"proposal": proposal}))
        return value

    monkeypatch.setattr("builtins.input", answer)
    assert run_review([]) == 2
    assert stored_plan(p)["status"] == "pending" and len(markers()) == 1


async def test_helper_lists_notes_and_assets_by_number(
    notes, asset_write, tmp_path, monkeypatch, capsys
):
    from test_note_resolution import pending

    from kix_mcp_server.writes import service

    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    monkeypatch.setattr("test_note_resolution.configured", lambda *_: None)
    note = await pending(notes, tmp_path, monkeypatch)
    tty(monkeypatch, ["3", "9", "2", EVIDENCE, "ja"])
    assert run_review([]) == 0
    output = capsys.readouterr().out
    assert "1) asset create_asset" in output and "2) ticket add_note" in output
    assert "Ungültige Auswahl" in output
    assert service.inspect_plan(note.plan_id).state == "closed_not_written"
    assert stored_plan(p)["status"] == "pending"
    tty(monkeypatch, ["3"])
    assert run_review([]) == 1
    assert "Ein ungeklärter Vorgang gefunden" in capsys.readouterr().out


@pytest.mark.parametrize("answers,code", [(["3", ""], 1), (["3", "x", "x", "x"], 2)])
async def test_helper_abort_or_typos_close_nothing(
    asset_write, tmp_path, monkeypatch, capsys, answers, code
):
    workbench(tmp_path, monkeypatch)
    tty(monkeypatch, answers)
    assert run_review([]) == code
    assert "Kein ungeklärter Vorgang" in capsys.readouterr().out


async def test_helper_skips_unreadable_and_open_plans(asset_write, tmp_path, monkeypatch, capsys):
    workbench(tmp_path, monkeypatch)
    p = await asset_ops.prepare_asset(**CREATE)
    broken = store.directory() / ("b" * 32 + ".json")
    broken.write_text("{}")
    broken.chmod(0o600)
    tty(monkeypatch, ["3", p["plan_id"]])
    assert run_review([]) == 2
    output = capsys.readouterr().out
    assert "Übersprungen: 1" in output and "Kein ungeklärter Vorgang" in output
    assert stored_plan(p)["status"] == "planned"


async def test_helper_explains_a_rejected_finding(asset_write, tmp_path, monkeypatch, capsys):
    workbench(tmp_path, monkeypatch)
    p = await rejected(asset_write)
    tty(monkeypatch, ["3", "zu kurz", "ja"])
    assert run_review([]) == 2
    output = capsys.readouterr().out
    assert "20 bis 4000 Zeichen" in output and "nicht neu vorbereiten" in output
    assert stored_plan(p)["status"] == "pending" and len(markers()) == 1
