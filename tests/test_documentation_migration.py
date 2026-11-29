"""Run the published migration command only against synthetic Claude configuration."""

import json
import stat
from pathlib import Path

import pytest

GUIDE = Path(__file__).resolve().parents[1] / "docs/claude-migration.md"


def command():
    block = GUIDE.read_text().split("```sh\n", 1)[1].split("\n```", 1)[0]
    return block.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]


def config_at(tmp_path, data):
    path = tmp_path / "Library/Application Support/Claude/claude_desktop_config.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data))
    return path


def test_documented_migration_preserves_preferences_other_servers_and_private_backup(
    tmp_path, monkeypatch, capsys
):
    original = {
        "mcpServers": {
            "kix": {"command": "uv", "args": ["run", "kix-mcp-server"]},
            "other": {"command": "other", "env": {"TOKEN": "SYNTHETIC-PRIVATE"}},
        },
        "preferences": {"someSetting": [True, 4]},
    }
    config = config_at(tmp_path, original)
    raw = config.read_bytes()
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    exec(compile(command(), "<documented-migration>", "exec"), {})
    expected = json.loads(raw)
    del expected["mcpServers"]["kix"]
    assert json.loads(config.read_text()) == expected
    backups = list(config.parent.glob("*.bak"))
    assert len(backups) == 1 and backups[0].read_bytes() == raw
    assert stat.S_IMODE(backups[0].stat().st_mode) == 0o600
    assert stat.S_IMODE(config.stat().st_mode) == 0o600
    assert "SYNTHETIC-PRIVATE" not in capsys.readouterr().out


@pytest.mark.parametrize("kind", ["missing_entry", "different_command", "symlink", "bad_json"])
def test_documented_migration_aborts_without_modifying_unexpected_configuration(
    tmp_path, monkeypatch, kind
):
    data = {"mcpServers": {}}
    if kind == "different_command":
        data["mcpServers"]["kix"] = {"command": "other", "args": ["something-else"]}
    config = config_at(tmp_path, data)
    if kind == "bad_json":
        config.write_text("{broken")
    if kind == "symlink":
        target = config.with_name("original.json")
        config.rename(target)
        config.symlink_to(target)
    raw = config.read_bytes()
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    with pytest.raises((SystemExit, json.JSONDecodeError)):
        exec(compile(command(), "<documented-migration>", "exec"), {})
    assert config.read_bytes() == raw
    assert not list(config.parent.glob("*.bak"))
