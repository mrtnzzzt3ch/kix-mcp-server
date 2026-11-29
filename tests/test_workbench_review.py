"""The local reviewer grants no approval on EOF, non-TTY, altered content or declined prompts."""

import json
import stat
import sys

import pytest
from test_asset_writes import asset_write as asset_write_fixture
from test_mcp_creation import ARGS
from test_mcp_creation import creation as creation_fixture
from test_workbench_storage import configured, policy

from kix_mcp_server.workbench_review import install_launcher, run_review
from kix_mcp_server.writes import service

creation = creation_fixture
asset_write = asset_write_fixture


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
    answers = ["2", "ticket", preview.plan_id] + ([] if decision is None else [decision])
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
        return {
            "Aktion (1/2/3): ": "2",
            "Bereich (ticket/asset): ": "ticket",
            "Plan-ID: ": preview.plan_id,
        }[prompt]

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
    tty(monkeypatch, ["other"])
    assert run_review([]) == 2


def test_review_new_process_and_keyboard_interrupt(tmp_path, monkeypatch):
    from kix_mcp_server import workbench_config as config

    root, path = configured(tmp_path, monkeypatch)
    monkeypatch.setattr(config, "_active", None)
    tty(monkeypatch, ["other"])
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
    tty(monkeypatch, ["2", "asset", preview["plan_id"], "ja"])
    assert run_review([]) == 0
    assert len(asset_write["requests"]) == before
    assert "Data" in capsys.readouterr().out
    config._active.password = SecretStr("synthetic-secret")
    result = await asset_ops.execute_asset(preview["plan_id"], preview["sha256"], "create_asset")
    assert result.asset_id == 2


def test_bad_review_area_never_grants(tmp_path, monkeypatch):
    configured(tmp_path, monkeypatch)
    tty(monkeypatch, ["2", "bad", "a" * 32])
    assert run_review([]) == 2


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
    answers = iter(["2", "asset", preview["plan_id"]])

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
        os.write(master, b"x\n")
        stdout, stderr = process.communicate(timeout=10)
        assert process.returncode == 2 and "KIX Aenderungen" in stdout, (stdout, stderr)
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
