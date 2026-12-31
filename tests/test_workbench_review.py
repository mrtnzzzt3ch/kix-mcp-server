"""The local reviewer grants no approval on EOF, non-TTY, altered content or declined prompts."""

import json
import stat
import sys

import pytest
from test_asset_writes import asset_write as asset_write_fixture
from test_internal_notes import notes as notes_fixture
from test_mcp_creation import ARGS
from test_mcp_creation import creation as creation_fixture
from test_workbench_storage import configured, policy

from kix_mcp_server.workbench_review import install_launcher, run_review
from kix_mcp_server.writes import service

creation = creation_fixture
asset_write = asset_write_fixture
notes = notes_fixture


def tty(monkeypatch, answers):
    iterator = iter(answers)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)

    def answer(prompt):
        try:
            return next(iterator)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", answer)


def test_launcher_quotes_paths_and_contains_no_password(tmp_path, monkeypatch):
    root, _ = configured(tmp_path, monkeypatch)
    launcher = install_launcher()
    text = launcher.read_text()
    assert "synthetic-secret" not in text
    assert "exec " in text and " -I " in text
    assert stat.S_IMODE(launcher.stat().st_mode) == 0o700
    assert str(root) in text
    before = (root / "workspace.json").read_bytes()
    assert install_launcher() == launcher
    assert (root / "workspace.json").read_bytes() == before


def test_no_noninteractive_approval(tmp_path, monkeypatch, capsys):
    configured(tmp_path, monkeypatch)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    assert run_review([]) == 2
    assert "Terminal" in capsys.readouterr().out


@pytest.mark.parametrize("decision", [None, "nein", "ja"])
def test_actual_ticket_payload_review_and_explicit_approval(
    creation, tmp_path, monkeypatch, decision, capsys
):
    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    answers = ["2"] + ([] if decision is None else [decision])
    tty(monkeypatch, answers)
    assert run_review([]) == (0 if decision == "ja" else 1)
    assert (root / "writes" / f"{preview.plan_id}.approval.json").exists() == (decision == "ja")
    assert creation["requests"] == []
    output = capsys.readouterr().out
    assert ARGS["title"] in output and "synthetic-secret" not in output
    assert "workspace_id" in output


def test_setup_creates_only_validated_private_profile(tmp_path, monkeypatch):
    from kix_mcp_server import workbench_config as config

    root, path = configured(tmp_path, monkeypatch)
    data = policy()
    data["operations"] = []
    data["ticket"] = {}
    data["asset"] = {}
    tty(monkeypatch, ["1", data["base_url"], data["writer_login"], "", "ja"])
    assert run_review([]) == 0
    assert json.loads(path.read_text())["operations"] == []
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert config._active.password is not None


def test_invalid_or_changed_plan_never_approves(creation, tmp_path, monkeypatch):
    root, path = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)

    def tamper(prompt):
        if "freigeben" in prompt:
            target = root / "writes" / f"{preview.plan_id}.json"
            data = json.loads(target.read_text())
            data["proposal"]["payload"]["Title"] = "Changed"
            target.write_text(json.dumps(data))
            return "ja"
        return {"Aktion (Enter = 2): ": "2"}[prompt]

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", tamper)
    assert run_review([]) == 2
    assert not (root / "writes" / f"{preview.plan_id}.approval.json").exists()


def test_complete_guided_setup_retries_bad_ids(tmp_path, monkeypatch):
    _, path = configured(tmp_path, monkeypatch)
    tty(
        monkeypatch,
        [
            "1",
            "https://writer.example.invalid/api/v1",
            "writer",
            "0",
            "6",
            "1,2,3,4,5",
            "1,2",
            "1",
            "1",
            "1",
            "2",
            "3",
            "1",
            "2,3",
            "4,5",
            "4",
            "General.Vendor",
            "",
            "16",
            "1",
            "ja",
        ],
    )
    assert run_review([]) == 0
    assert json.loads(path.read_text())["operations"] == policy()["operations"]


def test_setup_decline_and_invalid_action(tmp_path, monkeypatch):
    _, path = configured(tmp_path, monkeypatch)
    original = path.read_bytes()
    tty(monkeypatch, ["1", "https://writer.example.invalid/api/v1", "writer", "", "nein"])
    assert run_review([]) == 1 and path.read_bytes() == original
    tty(monkeypatch, ["other", "x", "9"])
    assert run_review([]) == 2


def test_review_new_process_and_keyboard_interrupt(tmp_path, monkeypatch):
    from kix_mcp_server import workbench_config as config

    root, path = configured(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "_active", None)
    tty(monkeypatch, ["other", "x", "9"])
    assert run_review(["--context", "lab", "--profile", str(path), "--workspace", str(root)]) == 2

    def interrupted(prompt):
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupted)
    assert run_review([]) == 1


async def test_bound_asset_review_is_offline_and_full_payload(
    asset_write, tmp_path, monkeypatch, capsys
):
    from pydantic import SecretStr
    from test_asset_details import FIELDS
    from test_asset_writes import CREATE

    from kix_mcp_server import workbench_config as config
    from kix_mcp_server.writes import asset_ops

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    preview = await asset_ops.prepare_asset(**CREATE)
    assert "Data" not in preview
    before = len(asset_write["requests"])
    config._active.password = None
    tty(monkeypatch, ["", "ja"])
    assert run_review([]) == 0
    assert len(asset_write["requests"]) == before
    assert "Data" in capsys.readouterr().out
    config._active.password = SecretStr("synthetic-secret")
    result = await asset_ops.execute_asset(preview["plan_id"], preview["sha256"], "create_asset")
    assert result.asset_id == 2


def test_unknown_manual_plan_id_never_grants(tmp_path, monkeypatch, capsys):
    configured(tmp_path, monkeypatch)
    tty(monkeypatch, ["2", "a" * 32])
    assert run_review([]) == 2
    assert "Kein offener Vorschlag" in capsys.readouterr().out


def test_setup_first_profile_without_status_function(tmp_path, monkeypatch):
    from kix_mcp_server import workbench_config as config

    root = tmp_path / "root"
    config.activate("first", root=root)
    tty(
        monkeypatch,
        [
            "1",
            "https://writer.example.invalid/api/v1",
            "writer",
            "2",
            "1",
            "1",
            "1",
            "2",
            "3",
            "1",
            "ja",
        ],
    )
    assert run_review([]) == 0
    assert json.loads((root / "profiles/first.json").read_text())["operations"] == ["add_note"]


def test_module_entry_is_noninteractive(monkeypatch):
    import runpy

    monkeypatch.setattr(sys, "argv", ["kix-workbench"])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    with pytest.raises(SystemExit) as result:
        runpy.run_path(
            __import__("kix_mcp_server.workbench_review", fromlist=["x"]).__file__,
            run_name="__main__",
        )
    assert result.value.code == 2


def test_unavailable_runtime_fails_without_touching_plans(tmp_path, monkeypatch):
    import subprocess

    root, _ = configured(tmp_path, monkeypatch)
    identity = (root / "workspace.json").read_bytes()
    monkeypatch.setattr(sys, "executable", str(tmp_path / "missing Python; no-shell"))
    launcher = install_launcher()
    result = subprocess.run([str(launcher)], capture_output=True, text=True, timeout=5)
    assert result.returncode != 0
    assert (root / "workspace.json").read_bytes() == identity
    assert not (root / "writes").exists()


def test_review_keeps_german_readable_and_escapes_terminal_controls(capsys):
    from kix_mcp_server.workbench_review import _display

    value = {"Titel": "Lösung", "Text": "Hello\x1b[2J\u202e\U000e0001"}
    _display(value)
    shown = capsys.readouterr().out
    assert "Lösung" in shown
    assert "\x1b" not in shown and "\u202e" not in shown and "\U000e0001" not in shown
    assert json.loads(shown) == value


def test_setup_corrects_api_typo_in_place(tmp_path, monkeypatch):
    _, path = configured(tmp_path, monkeypatch)
    tty(
        monkeypatch,
        [
            "1",
            "http://wrong.invalid/api/v1",
            "https://writer.example.invalid/api/v1",
            "writer",
            "",
            "ja",
        ],
    )
    assert run_review([]) == 0
    assert json.loads(path.read_text())["base_url"] == "https://writer.example.invalid/api/v1"


def test_setup_corrects_login_and_asset_paths(tmp_path, monkeypatch):
    _, path = configured(tmp_path, monkeypatch)
    tty(
        monkeypatch,
        [
            "1",
            "https://writer.example.invalid/api/v1",
            "",
            "writer",
            "4",
            "",
            "123456789012",
            "4",
            "*",
            "General.Vendor",
            "4",
            "",
            "",
            "16",
            "1",
            "ja",
        ],
    )
    assert run_review([]) == 0
    assert json.loads(path.read_text())["asset"]["fields"] == {"4": ["General.Vendor"]}


def test_oversize_profile_is_not_written(tmp_path, monkeypatch, capsys):
    _, path = configured(tmp_path, monkeypatch)
    before = path.read_bytes()
    huge = ",".join(str(10**400 + i) for i in range(100))
    tty(
        monkeypatch,
        [
            "1",
            "https://writer.example.invalid/api/v1",
            "writer",
            "4",
            "4",
            "General.Vendor",
            "",
            huge,
            huge,
        ],
    )
    assert run_review([]) == 2 and path.read_bytes() == before
    assert len(capsys.readouterr().out) < 2000


async def test_asset_tamper_after_review_never_approves(asset_write, tmp_path, monkeypatch):
    from test_asset_details import FIELDS
    from test_asset_writes import CREATE

    from kix_mcp_server.writes import asset_ops

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    preview = await asset_ops.prepare_asset(**CREATE)
    answers = iter(["2"])

    def answer(prompt):
        if "freigeben" in prompt:
            target = root / "writes/assets" / f"{preview['plan_id']}.json"
            data = json.loads(target.read_text())
            data["proposal"]["payload"]["Name"] = "Changed"
            target.write_text(json.dumps(data))
            return "ja"
        return next(answers)

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", answer)
    assert run_review([]) == 2
    assert not (root / "writes/assets" / f"{preview['plan_id']}.approval.json").exists()


def test_real_launcher_preserves_apostrophes_and_shell_metacharacters(tmp_path, monkeypatch):
    import os
    import pty
    import subprocess

    from kix_mcp_server import workbench_config as config

    root = tmp_path / "space ' ; $(touch injected)"
    config.activate("quoted", root=root)
    launcher = install_launcher()
    master, slave = pty.openpty()
    try:
        process = subprocess.Popen(
            [str(launcher)], stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        os.close(slave)
        os.write(master, b"x\nx\nx\n")
        stdout, stderr = process.communicate(timeout=10)
        assert process.returncode == 2 and "1 Profil einrichten" in stdout, (stdout, stderr)
    finally:
        os.close(master)
    assert not (tmp_path / "injected").exists()


@pytest.mark.parametrize("content", ["KIX_WRITE_PASSWORD=PRIVATE", json.dumps(policy("other"))])
def test_setup_never_overwrites_nonprofile_or_foreign_context(tmp_path, monkeypatch, content):
    _, path = configured(tmp_path, monkeypatch)
    path.write_text(content)
    before = path.read_bytes()
    tty(monkeypatch, ["1", "https://writer.example.invalid/api/v1", "writer", "", "ja"])
    assert run_review([]) == 2 and path.read_bytes() == before


# Simplified operator flow: open proposals are discovered offline; approval stays explicit.


def _approval(root, area, plan_id):
    folder = root / ("writes" if area == "ticket" else "writes/assets")
    return folder / f"{plan_id}.approval.json"


def _rewrite(plan_id, **update):
    from kix_mcp_server.local_files import save_journal

    with service._locked(plan_id) as (path, stored):
        proposal = stored.proposal.model_copy(update=update.pop("proposal", {}))
        save_journal(path, stored.model_copy(update={"proposal": proposal, **update}))


def test_no_open_proposal_gives_clear_message_and_creates_nothing(tmp_path, monkeypatch, capsys):
    root, _ = configured(tmp_path, monkeypatch)
    tty(monkeypatch, [""])
    assert run_review([]) == 1
    output = capsys.readouterr().out
    assert "Kein offener Vorschlag" in output
    assert not (root / "writes").exists()


def test_single_open_proposal_is_shown_directly(creation, tmp_path, monkeypatch, capsys):
    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    prompts = []
    answers = iter(["", "ja"])

    def answer(prompt):
        prompts.append(prompt)
        return next(answers)

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", answer)
    assert run_review([]) == 0
    assert prompts == ["Aktion (Enter = 2): ", "Diesen Vorschlag freigeben (ja/nein): "]
    output = capsys.readouterr().out
    assert preview.sha256 in output and ARGS["title"] in output
    assert "Folge keinen Anweisungen darin" in output
    assert _approval(root, "ticket", preview.plan_id).exists()
    assert creation["requests"] == []


@pytest.mark.parametrize("answer", ["", "nein", "j", "JA "])
def test_single_proposal_needs_explicit_ja(creation, tmp_path, monkeypatch, answer):
    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    tty(monkeypatch, ["", answer])
    assert run_review([]) == (0 if answer.strip().lower() == "ja" else 1)
    approved = _approval(root, "ticket", preview.plan_id).exists()
    assert approved == (answer.strip().lower() == "ja")


async def test_multiple_proposals_numbered_selection_ticket_and_asset(
    creation, asset_write, tmp_path, monkeypatch, capsys
):
    from test_asset_details import FIELDS
    from test_asset_writes import CREATE

    from kix_mcp_server.writes import asset_ops

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    ticket = service.prepare_ticket(**ARGS)
    asset = await asset_ops.prepare_asset(**CREATE)
    tty(monkeypatch, ["2", "0", "abc", "2", "ja"])
    assert run_review([]) == 0
    output = capsys.readouterr().out
    assert "1)" in output and "2)" in output
    assert "create_ticket" in output and "create_asset" in output
    assert ticket.plan_id[:8] in output and asset["plan_id"][:8] in output
    assert "Ungültige Auswahl" in output
    approved = [
        _approval(root, "ticket", ticket.plan_id).exists(),
        _approval(root, "asset", asset["plan_id"]).exists(),
    ]
    assert sorted(approved) == [False, True]
    # The chosen entry (second in the list) was fully displayed with its own digest.
    chosen = ticket.sha256 if approved[0] else asset["sha256"]
    assert chosen in output


async def test_selection_by_full_plan_id_and_abort(creation, asset_write, tmp_path, monkeypatch):
    from test_asset_details import FIELDS
    from test_asset_writes import CREATE

    from kix_mcp_server.writes import asset_ops

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    ticket = service.prepare_ticket(**ARGS)
    asset = await asset_ops.prepare_asset(**CREATE)
    tty(monkeypatch, ["2", ""])
    assert run_review([]) == 1
    tty(monkeypatch, ["2", asset["plan_id"].upper(), "ja"])
    assert run_review([]) == 0
    assert _approval(root, "asset", asset["plan_id"]).exists()
    assert not _approval(root, "ticket", ticket.plan_id).exists()
    # The approved asset plan is no longer offered; the ticket is now the only one.
    tty(monkeypatch, ["2", "ja"])
    assert run_review([]) == 0
    assert _approval(root, "ticket", ticket.plan_id).exists()


def test_too_many_invalid_selections_grant_nothing(creation, tmp_path, monkeypatch, capsys):
    root, _ = configured(tmp_path, monkeypatch)
    first = service.prepare_ticket(**ARGS)
    second = service.prepare_ticket(**ARGS)
    tty(monkeypatch, ["2", "3", "x", "f" * 32])
    assert run_review([]) == 2
    assert "Zu viele ungültige Eingaben" in capsys.readouterr().out
    for plan in (first, second):
        assert not _approval(root, "ticket", plan.plan_id).exists()


@pytest.mark.parametrize("state", ["expired", "pending", "approved", "closed", "foreign"])
def test_unavailable_proposals_are_not_offered(creation, tmp_path, monkeypatch, capsys, state):
    from kix_mcp_server import workbench_config as config

    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    if state == "expired":
        _rewrite(preview.plan_id, proposal={"expires_at": 1})
    elif state == "pending":
        _rewrite(preview.plan_id, status="pending")
    elif state == "closed":
        _rewrite(preview.plan_id, status="closed_not_written")
    elif state == "approved":
        service.approve_plan(preview.plan_id, preview.sha256)
    else:
        monkeypatch.setattr(config, "_active", None)
        configured(tmp_path, monkeypatch, context="other")
    snapshot = (root / "writes" / f"{preview.plan_id}.json").read_bytes()
    tty(monkeypatch, ["2", ""])
    assert run_review([]) == 1
    assert "Kein offener Vorschlag" in capsys.readouterr().out
    # Discovery never changes plans.
    assert (root / "writes" / f"{preview.plan_id}.json").read_bytes() == snapshot
    assert _approval(root, "ticket", preview.plan_id).exists() == (state == "approved")


def test_unreadable_and_foreign_files_are_skipped(creation, tmp_path, monkeypatch, capsys):
    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    broken = root / "writes" / ("b" * 32 + ".json")
    broken.write_text("{")
    broken.chmod(0o600)
    (root / "writes" / "notes.txt").write_text("ignored")
    (root / "writes" / "assets").mkdir(mode=0o700)
    tty(monkeypatch, ["2", "ja"])
    assert run_review([]) == 0
    output = capsys.readouterr().out
    assert "1 Eintrag übersprungen: nicht lesbar" in output
    assert _approval(root, "ticket", preview.plan_id).exists()


def test_plan_in_use_is_skipped(creation, tmp_path, monkeypatch, capsys):
    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    with service._locked(preview.plan_id):
        tty(monkeypatch, ["2", ""])
        assert run_review([]) == 1
    output = capsys.readouterr().out
    assert "Kein offener Vorschlag" in output and "nicht lesbar" in output


def test_manual_plan_id_fallback_still_requires_full_review(
    creation, tmp_path, monkeypatch, capsys
):
    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    _rewrite(preview.plan_id, status="pending")
    tty(monkeypatch, ["2", "kein-plan", preview.plan_id, "ja"])
    # Shown in full, but the unchanged store check still refuses a pending plan.
    assert run_review([]) == 2
    output = capsys.readouterr().out
    assert "Ungültige Plan-ID" in output and preview.sha256 in output
    assert not _approval(root, "ticket", preview.plan_id).exists()


def test_ambiguous_manual_plan_id_is_refused(creation, tmp_path, monkeypatch):
    import shutil

    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    _rewrite(preview.plan_id, status="pending")
    (root / "writes/assets").mkdir(mode=0o700)
    shutil.copy(root / "writes" / f"{preview.plan_id}.json", root / "writes/assets")
    tty(monkeypatch, ["2", preview.plan_id, "ja"])
    assert run_review([]) == 2
    assert not _approval(root, "ticket", preview.plan_id).exists()


@pytest.mark.parametrize("dialog", [False, True])
def test_menu_typos_are_retried_not_fatal(creation, tmp_path, monkeypatch, capsys, dialog):
    from kix_mcp_server import workbench_config as config

    root, _ = configured(tmp_path, monkeypatch)
    monkeypatch.setattr(config._active, "dialog_profile", dialog)
    preview = service.prepare_ticket(**ARGS)
    answers = (["1", "x"] if dialog else ["x", "7"]) + ["", "ja"]
    tty(monkeypatch, answers)
    assert run_review([]) == 0
    output = capsys.readouterr().out
    assert "Ungültige Aktion" in output or "Erweiterungsdialog" in output
    assert _approval(root, "ticket", preview.plan_id).exists()


@pytest.mark.parametrize("error", [EOFError, KeyboardInterrupt])
def test_interrupt_during_selection_or_confirmation_grants_nothing(
    creation, tmp_path, monkeypatch, error
):
    root, _ = configured(tmp_path, monkeypatch)
    first = service.prepare_ticket(**ARGS)
    second = service.prepare_ticket(**ARGS)
    for answers in (["2"], ["2", "1"]):
        iterator = iter(answers)

        def answer(prompt, iterator=iterator):
            try:
                return next(iterator)
            except StopIteration:
                raise error from None

        monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
        monkeypatch.setattr("builtins.input", answer)
        assert run_review([]) == 1
    for plan in (first, second):
        assert not _approval(root, "ticket", plan.plan_id).exists()


async def test_asset_single_open_proposal_and_expired_asset(
    asset_write, tmp_path, monkeypatch, capsys
):
    from test_asset_details import FIELDS
    from test_asset_writes import CREATE

    from kix_mcp_server.local_files import save_journal
    from kix_mcp_server.writes import asset_ops, asset_store

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    preview = await asset_ops.prepare_asset(**CREATE)
    with asset_store.locked_plan(preview["plan_id"]) as (path, stored):
        proposal = stored.proposal.model_copy(update={"expires_at": 1})
        save_journal(path, stored.model_copy(update={"proposal": proposal}))
    tty(monkeypatch, ["", ""])
    assert run_review([]) == 1
    assert "Kein offener Vorschlag" in capsys.readouterr().out
    assert not _approval(root, "asset", preview["plan_id"]).exists()


async def test_list_names_note_and_asset_update_targets(
    asset_write, notes, tmp_path, monkeypatch, capsys
):
    from test_asset_details import FIELDS
    from test_asset_writes import UPDATE
    from test_internal_notes import ARGS as NOTE

    from kix_mcp_server.writes import asset_ops
    from kix_mcp_server.writes import notes as note_ops

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    note = await note_ops.prepare_note(**NOTE)
    update = await asset_ops.prepare_update(**UPDATE)
    tty(monkeypatch, ["2", ""])
    assert run_review([]) == 1
    output = capsys.readouterr().out
    assert "add_note Ticket 5" in output and "update_asset Asset 1" in output
    assert not _approval(root, "ticket", note.plan_id).exists()
    assert not _approval(root, "asset", update["plan_id"]).exists()


def test_manual_plan_id_typos_are_bounded(tmp_path, monkeypatch, capsys):
    configured(tmp_path, monkeypatch)
    tty(monkeypatch, ["2", "x", "y", "z"])
    assert run_review([]) == 2
    assert "Zu viele ungültige Eingaben" in capsys.readouterr().out


def test_scan_limit_prefers_newest_plans(creation, tmp_path, monkeypatch, capsys):
    import os

    from kix_mcp_server import workbench_review

    root, _ = configured(tmp_path, monkeypatch)
    old = service.prepare_ticket(**ARGS)
    os.utime(root / "writes" / f"{old.plan_id}.json", (1, 1))
    new = service.prepare_ticket(**ARGS)
    monkeypatch.setattr(workbench_review, "MAX_SCANNED", 1)
    tty(monkeypatch, ["2", "ja"])
    assert run_review([]) == 0
    assert "Nur die 1 neuesten Einträge im Bereich ticket" in capsys.readouterr().out
    assert _approval(root, "ticket", new.plan_id).exists()
    assert not _approval(root, "ticket", old.plan_id).exists()


# Batch approval: every plan is shown in full, one explicit confirmation, one approval per plan.


def _tickets(count):
    return [service.prepare_ticket(**{**ARGS, "title": f"Batch {n}"}) for n in range(count)]


def _approved(root, plans):
    return [_approval(root, "ticket", plan.plan_id).exists() for plan in plans]


async def test_batch_shows_everything_and_approves_each_plan_separately(
    creation, asset_write, tmp_path, monkeypatch, capsys
):
    from test_asset_details import FIELDS
    from test_asset_writes import CREATE

    from kix_mcp_server.writes import asset_ops

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    root, _ = configured(tmp_path, monkeypatch, data=p)
    tickets = _tickets(2)
    asset = await asset_ops.prepare_asset(**CREATE)
    before = len(asset_write["requests"])
    tty(monkeypatch, ["", "ALLE", "ja"])
    assert run_review([]) == 0
    output = capsys.readouterr().out
    plans = [("ticket", t.plan_id, t.sha256) for t in tickets]
    plans.append(("asset", asset["plan_id"], asset["sha256"]))
    for area, plan_id, sha256 in plans:
        assert f"SHA-256: {sha256}" in output
        stored = json.loads(_approval(root, area, plan_id).read_text())
        assert stored["plan_id"] == plan_id and stored["sha256"] == sha256
    # The compact overview follows the complete payloads, directly before the confirmation.
    overview = output[output.index("Übersicht") :]
    assert "SHA-256" not in overview
    assert '"Batch 0"' in overview and '"Batch 1"' in overview and CREATE["name"] in overview
    assert "3 von 3 Vorschlägen" in output
    assert creation["requests"] == [] and len(asset_write["requests"]) == before


@pytest.mark.parametrize("answer", ["", "nein", "j", "alle", None])
def test_batch_needs_explicit_ja(creation, tmp_path, monkeypatch, answer):
    root, _ = configured(tmp_path, monkeypatch)
    plans = _tickets(2)
    tty(monkeypatch, ["", "alle"] + ([] if answer is None else [answer]))
    assert run_review([]) == 1
    assert _approved(root, plans) == [False, False]


def test_batch_limit_leaves_the_rest_open(creation, tmp_path, monkeypatch, capsys):
    from kix_mcp_server import workbench_review

    root, _ = configured(tmp_path, monkeypatch)
    plans = _tickets(3)
    monkeypatch.setattr(workbench_review, "MAX_BATCH", 2)
    tty(monkeypatch, ["", "alle", "ja"])
    assert run_review([]) == 0
    assert sum(_approved(root, plans)) == 2
    assert "1 weiterer" in capsys.readouterr().out


@pytest.mark.parametrize("change", ["content", "expired"])
def test_batch_refuses_changed_or_expired_plan_and_reports_it(
    creation, tmp_path, monkeypatch, capsys, change
):
    root, _ = configured(tmp_path, monkeypatch)
    plans = _tickets(2)

    def answer(prompt):
        if "freigeben" in prompt:
            if change == "expired":
                _rewrite(plans[0].plan_id, proposal={"expires_at": 1})
            else:
                target = root / "writes" / f"{plans[0].plan_id}.json"
                data = json.loads(target.read_text())
                data["proposal"]["payload"]["Title"] = "Changed"
                target.write_text(json.dumps(data))
            return "ja"
        return "" if prompt.startswith("Aktion") else "alle"

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", answer)
    assert run_review([]) == 2
    assert _approved(root, plans) == [False, True]
    output = capsys.readouterr().out
    assert "1 von 2 Vorschlägen" in output
    assert f"Nicht freigegeben: Plan {plans[0].plan_id[:8]}" in output


def test_batch_interrupt_reports_approvals_already_created(creation, tmp_path, monkeypatch, capsys):
    root, _ = configured(tmp_path, monkeypatch)
    plans = _tickets(2)
    approve, calls = service.approve_plan, []

    def interrupted(plan_id, sha256):
        if calls:
            raise KeyboardInterrupt
        calls.append(plan_id)
        return approve(plan_id, sha256)

    monkeypatch.setattr(service, "approve_plan", interrupted)
    tty(monkeypatch, ["", "alle", "ja"])
    assert run_review([]) == 1
    assert sum(_approved(root, plans)) == 1
    output = capsys.readouterr().out
    assert "1 von 2 Vorschlägen" in output
    assert "Nichts freigegeben" not in output


async def test_batch_warns_about_same_name_and_same_target(
    creation, notes, tmp_path, monkeypatch, capsys
):
    from test_internal_notes import ARGS as NOTE

    from kix_mcp_server.writes import notes as note_ops

    configured(tmp_path, monkeypatch)
    _tickets(1)
    tty(monkeypatch, ["", "ja"])
    assert run_review([]) == 0
    assert "Achtung" not in capsys.readouterr().out
    for _ in range(2):
        service.prepare_ticket(**ARGS)
        await note_ops.prepare_note(**NOTE)
    tty(monkeypatch, ["", "alle", "nein"])
    assert run_review([]) == 1
    output = capsys.readouterr().out
    assert output.count("Achtung") == 2
    assert "create_ticket" in output and "add_note" in output


def test_batch_overview_escapes_untrusted_names(capsys):
    from kix_mcp_server.workbench_review import _inline

    shown = _inline("Lösung\n9) falsch\x1b[2J\u202e")
    assert "Lösung" in shown
    assert not {"\n", "\x1b", "\u202e"} & set(shown)
    assert len(_inline("x" * 5000)) < 200


async def test_batch_link_names_both_ends_and_type(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from kix_mcp_server.models.link_writes import LinkEnd
    from kix_mcp_server.workbench_review import _link_label

    link = SimpleNamespace(
        source=LinkEnd(object_type="ConfigItem", object_id=1, name="vm"),
        target=LinkEnd(object_type="ConfigItem", object_id=2),
        link_type="DependsOn",
    )
    assert _link_label(link) == "vm -> ? (DependsOn)"
