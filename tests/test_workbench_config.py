"""A desktop writer cannot borrow ambient credentials, gates or another profile."""

import json

import pytest
from test_workbench_storage import configured, policy

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.workbench_config import activate, current_binding, load_profile
from kix_mcp_server.writes.service import settings_for_writing


def test_isolated_credentials_and_operation_gates(tmp_path, monkeypatch):
    configured(tmp_path, monkeypatch)
    monkeypatch.setenv("KIX_WRITE_PASSWORD", "wrong")
    monkeypatch.setenv("KIX_WRITE_BASE_URL", "https://wrong.invalid/api/v1")
    config = settings_for_writing()
    assert config.password.get_secret_value() == "synthetic-secret"
    assert config.base_url.host == "writer.example.invalid"
    assert "synthetic-secret" not in repr(config)
    from kix_mcp_server.config import KixSettings
    from kix_mcp_server.seed.config import SeedSettings

    for cls in (KixSettings, SeedSettings):
        with pytest.raises(KixError, match="workbench"):
            cls()


@pytest.mark.parametrize(
    "kind", ["missing", "open", "symlink", "duplicate", "unknown", "invalid", "oversize"]
)
def test_bad_profiles_no_fallback(tmp_path, monkeypatch, kind):
    _, path = configured(tmp_path, monkeypatch)
    if kind == "missing":
        path.unlink()
    elif kind == "open":
        path.chmod(0o644)
    elif kind == "symlink":
        target = path.with_suffix(".other")
        path.rename(target)
        path.symlink_to(target)
    elif kind == "duplicate":
        path.write_text('{"context_id":"PRIVATE","context_id":"other"}')
    elif kind == "unknown":
        path.write_text(json.dumps(policy() | {"PRIVATE": "secret"}))
    elif kind == "invalid":
        path.write_text("PRIVATE not-json")
    else:
        path.write_text("PRIVATE" * 10000)
    with pytest.raises(KixError) as error:
        settings_for_writing()
    assert "PRIVATE" not in str(error.value)


def test_target_binding_and_no_active_operations(tmp_path, monkeypatch):
    _, path = configured(tmp_path, monkeypatch)
    current_binding("create_ticket")
    changed = policy()
    changed["writer_login"] = "other"
    path.write_text(json.dumps(changed))
    with pytest.raises(KixError, match="restart"):
        current_binding("create_ticket")


def test_disabled_operation_before_credentials(tmp_path, monkeypatch):
    data = policy()
    data["operations"] = []
    data["ticket"] = {}
    data["asset"] = {}
    configured(tmp_path, monkeypatch, data=data, password=None)
    with pytest.raises(KixError, match="disabled"):
        settings_for_writing()


def test_profile_validation_and_immutable_process_selection(tmp_path, monkeypatch):
    _, path = configured(tmp_path, monkeypatch)
    with pytest.raises(KixError, match="bound"):
        activate("other", path, "PRIVATE")
    for change in (
        {"operations": ["create_ticket", "create_ticket"]},
        {"ticket": {}},
        {"asset": {}},
        {"base_url": "http://bad.invalid/api/v1"},
    ):
        path.write_text(json.dumps(policy() | change))
        with pytest.raises(KixError):
            load_profile(path)


def test_default_root_and_unbound_profile(tmp_path, monkeypatch):
    from pathlib import Path

    from kix_mcp_server import workbench_config as config

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert (
        config.default_root() == tmp_path / "Library/Application Support/kix-mcp-server/workbench"
    )
    with pytest.raises(KixError, match="No active"):
        config.get_profile()


@pytest.mark.parametrize(
    "kind", ["root", "profile", "identity", "context", "missing_identity", "research"]
)
def test_workspace_and_selection_fail_closed(tmp_path, monkeypatch, kind):
    from kix_mcp_server import workbench_config as config

    if kind == "root":
        with pytest.raises(KixError, match="absolute"):
            activate("lab", root=__import__("pathlib").Path("relative"))
        return
    if kind == "profile":
        with pytest.raises(KixError, match="absolute"):
            activate("lab", "relative.json", root=tmp_path / "root")
        return
    if kind == "research":
        from test_contexts import profile

        directory = profile(tmp_path)
        monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
        with pytest.raises(KixError, match="conflicting"):
            activate("lab")
        return
    root, path = configured(tmp_path, monkeypatch)
    if kind == "identity":
        (root / "workspace.json").write_text(json.dumps({"workspace_id": "f" * 32}))
        with pytest.raises(KixError, match="identity changed"):
            current_binding("create_ticket")
    elif kind == "context":
        p = policy("other")
        path.write_text(json.dumps(p))
        with pytest.raises(KixError, match="context"):
            current_binding("create_ticket")
    else:
        (root / "workspace.json").unlink()
        (root / "sentinel").write_text("keep")
        monkeypatch.setattr(config, "_active", None)
        with pytest.raises(KixError, match="nonempty"):
            activate("lab", path)
        assert not (root / "workspace.json").exists()


@pytest.mark.parametrize("password", [None, ""])
def test_missing_password_cannot_use_env(tmp_path, monkeypatch, password):
    configured(tmp_path, monkeypatch, password=password)
    monkeypatch.setenv("KIX_WRITE_PASSWORD", "PRIVATE-fallback")
    with pytest.raises(KixError, match="Missing workbench password"):
        settings_for_writing()


def test_profile_and_settings_validation_edges(tmp_path, monkeypatch):
    from kix_mcp_server import workbench_config as config
    from kix_mcp_server.writes.config import WriteSettings

    _, path = configured(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="cannot be overridden"):
        WriteSettings(username="PRIVATE")
    with pytest.raises(KixError, match="class"):
        config.policy_settings("create_asset").paths(True)
    changed = policy()
    changed["ticket"]["allowed_target_state_ids"] = []
    path.write_text(json.dumps(changed))
    with pytest.raises(KixError):
        config.load_profile(path)
