"""Private process contexts cannot fall back to another customer's configuration."""

import json

import pytest
from fastmcp import Client

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server
from kix_mcp_server.tools.diagnostics import server_info


def profile(tmp_path, name="customer-a", *, text=None):
    directory = tmp_path / name
    directory.mkdir(mode=0o700)
    file = directory / "reader.env"
    file.write_text(
        text
        or 'KIX_BASE_URL=https://a.example.invalid/api/v1\nKIX_USERNAME=reader-a\nKIX_PASSWORD="${PRIVATE_VAR}"\nKIX_CONTACT_EMAIL_ENABLED=false\n'
    )
    file.chmod(0o600)
    return directory


def test_context_ignores_inherited_credentials_dotenv_and_interpolation(tmp_path, monkeypatch):
    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    monkeypatch.setenv("KIX_BASE_URL", "https://wrong.example.invalid/api/v1")
    monkeypatch.setenv("KIX_USERNAME", "wrong")
    monkeypatch.setenv("KIX_PASSWORD", "wrong")
    monkeypatch.setenv("PRIVATE_VAR", "wrong")
    (tmp_path / ".env").write_text("KIX_USERNAME=also-wrong\nKIX_PASSWORD=also-wrong")
    config = KixSettings()
    assert config.base_url.host == "a.example.invalid" and config.username == "reader-a"
    assert config.password.get_secret_value() == "${PRIVATE_VAR}"


def test_server_diagnostics_load_no_reader_file_and_bind_selection(tmp_path, monkeypatch):
    first = profile(tmp_path)
    second = profile(tmp_path, "customer-b")
    (first / "reader.env").unlink()
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(first))
    create_server(modules=())
    result = server_info().model_dump(mode="json")
    assert result["context"] == {
        "context_id": "customer-a",
        "mode": "research",
        "business_writes": "blocked",
    }
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(second))
    assert server_info().model_dump(mode="json")["context"]["context_id"] == "customer-a"
    assert not any(
        key in json.dumps(result) for key in (str(first), "reader-a", "a.example.invalid")
    )


@pytest.mark.parametrize(
    "mode",
    [
        "missing",
        "open",
        "symlink",
        "bad_json",
        "duplicate",
        "syntax",
        "no_value",
        "unknown",
        "oversize",
    ],
)
async def test_bad_reader_file_fails_before_auth(tmp_path, monkeypatch, mode):
    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    file = directory / "reader.env"
    if mode == "missing":
        file.unlink()
    elif mode == "open":
        file.chmod(0o644)
    elif mode == "symlink":
        target = tmp_path / "other.env"
        file.rename(target)
        file.symlink_to(target)
    elif mode == "bad_json":
        file.write_text(file.read_text() + "KIX_ASSET_FIELDS=PRIVATE\n")
    elif mode == "duplicate":
        file.write_text(file.read_text() + "KIX_USERNAME=PRIVATE\n")
    elif mode == "syntax":
        file.write_text('KIX_PASSWORD="PRIVATE\n')
    elif mode == "no_value":
        file.write_text("KIX_USERNAME\n")
    elif mode == "unknown":
        file.write_text(file.read_text() + "OTHER=PRIVATE\n")
    else:
        file.write_text("#" + "PRIVATE" * 10000)
    async with Client(create_server(modules=("assets",))) as client:
        tool = "kix_get_asset_schema" if mode == "bad_json" else "kix_list_assets"
        args = {"class_id": 4} if mode == "bad_json" else {}
        result = await client.call_tool(tool, args, raise_on_error=False)
        assert result.is_error and "PRIVATE" not in result.content[0].text


@pytest.mark.parametrize("kind", ["relative", "empty", "missing", "open", "symlink", "name"])
def test_invalid_context_is_redacted_before_start(tmp_path, monkeypatch, kind):
    from kix_mcp_server.context import ContextConfigurationError

    directory = profile(tmp_path)
    value = str(directory)
    if kind == "relative":
        value = "customer-a"
    elif kind == "empty":
        value = ""
    elif kind == "missing":
        value = str(tmp_path / "not-there")
    elif kind == "open":
        directory.chmod(0o755)
    elif kind == "symlink":
        alias = tmp_path / "alias"
        alias.symlink_to(directory)
        value = str(alias)
    else:
        bad = tmp_path / "PRIVATE NAME"
        directory.rename(bad)
        value = str(bad)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", value)
    with pytest.raises(ContextConfigurationError) as error:
        create_server(modules=())
    assert value not in str(error.value) if value else "PRIVATE" not in str(error.value)


@pytest.mark.parametrize(
    "kind",
    [
        "write_switch",
        "write_settings",
        "asset_switch",
        "asset_settings",
        "seed",
        "faq",
        "attachments",
    ],
)
def test_research_context_rejects_mutators_before_reader_file(tmp_path, monkeypatch, kind):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.asset_config import AssetWriteSettings, AssetWriteSwitch
    from kix_mcp_server.attachment_config import AttachmentPolicy
    from kix_mcp_server.faq_config import FAQPolicy
    from kix_mcp_server.seed.config import SeedSettings
    from kix_mcp_server.writes.config import WriteSettings, WriteSwitch

    directory = profile(tmp_path)
    (directory / "reader.env").unlink()
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    for key in ("KIX_WRITE_ENABLED", "KIX_FAQ_ENABLED", "KIX_ATTACHMENTS_ENABLED"):
        monkeypatch.setenv(key, "true")
    classes = dict(
        write_switch=WriteSwitch,
        write_settings=WriteSettings,
        asset_switch=AssetWriteSwitch,
        asset_settings=AssetWriteSettings,
        seed=SeedSettings,
        faq=FAQPolicy,
        attachments=AttachmentPolicy,
    )
    with pytest.raises(KixError, match="disabled in research context"):
        classes[kind]()


async def test_mcp_mutators_cannot_use_old_flags_or_touch_pending(tmp_path, monkeypatch):
    from test_asset_writes import CREATE, UPDATE
    from test_internal_notes import ARGS as NOTE
    from test_mcp_creation import ARGS as TICKET
    from test_ticket_states import ARGS as STATE

    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    for key in (
        "ENABLED",
        "ASSET_CREATE_ENABLED",
        "ASSET_UPDATE_ENABLED",
        "NOTES_ENABLED",
        "STATE_CHANGE_ENABLED",
    ):
        monkeypatch.setenv("KIX_WRITE_" + key, "true")
    pending = tmp_path / ".kix-mcp-writes"
    pending.mkdir(mode=0o700)
    sentinel = pending / "synthetic.pending.json"
    sentinel.write_bytes(b"unchanged")
    sentinel.chmod(0o600)
    ids = dict(plan_id="a" * 32, sha256="b" * 64)
    async with Client(create_server()) as client:
        for tool, args in (
            ("kix_prepare_ticket", TICKET),
            ("kix_create_ticket", ids),
            ("kix_prepare_ticket_note", NOTE),
            ("kix_add_ticket_note", ids),
            ("kix_prepare_ticket_state", STATE),
            ("kix_set_ticket_state", ids),
            ("kix_prepare_asset", CREATE),
            ("kix_create_asset", ids),
            ("kix_prepare_asset_update", UPDATE),
            ("kix_update_asset", ids),
            ("kix_list_faq_articles", {}),
            ("kix_list_ticket_article_attachments", dict(ticket_id=1, article_id=1)),
        ):
            result = await client.call_tool(tool, args, raise_on_error=False)
            assert result.is_error and "disabled in research context" in result.content[0].text
    assert list(pending.iterdir()) == [sentinel] and sentinel.read_bytes() == b"unchanged"


def test_context_never_constructs_cwd_dotenv_sources_and_disallows_overrides(tmp_path, monkeypatch):
    from kix_mcp_server.asset_config import AssetPolicy
    from kix_mcp_server.contact_config import ContactPolicy
    from kix_mcp_server.context import ContextConfigurationError

    directory = profile(
        tmp_path,
        text='KIX_BASE_URL=https://a.example.invalid/api/v1\nKIX_USERNAME=reader-a\nKIX_PASSWORD=synthetic\nKIX_ASSET_FIELDS=\'{"4":["General.Model"]}\'\nKIX_CONTACT_EMAIL_ENABLED=false\n',
    )
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["General.Secret"]}')
    monkeypatch.setenv("KIX_CONTACT_EMAIL_ENABLED", "true")

    def reject(*args, **kwargs):
        pytest.fail("CWD dotenv source must not be constructed")

    monkeypatch.setattr("pydantic_settings.main.DotEnvSettingsSource", reject)
    assert KixSettings().username == "reader-a"
    assert AssetPolicy().paths(4) == ("General.Model",)
    assert not ContactPolicy().email_enabled
    with pytest.raises(ContextConfigurationError):
        KixSettings(username="PRIVATE")
    with pytest.raises(ContextConfigurationError):
        KixSettings(_env_file="PRIVATE")


def test_profile_nested_policy_error_is_controlled(tmp_path, monkeypatch):
    from kix_mcp_server.asset_config import AssetPolicy
    from kix_mcp_server.context import ContextConfigurationError

    directory = profile(tmp_path)
    file = directory / "reader.env"
    file.write_text(file.read_text() + "KIX_ASSET_FIELDS=" + "[" * 1500 + "]" * 1500)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    with pytest.raises(ContextConfigurationError):
        AssetPolicy()


@pytest.mark.parametrize("kind", ["owner", "file"])
def test_context_root_requires_owned_directory(tmp_path, monkeypatch, kind):
    import os

    from kix_mcp_server.context import ContextConfigurationError

    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    if kind == "owner":
        uid = os.getuid()
        monkeypatch.setattr("kix_mcp_server.context.os.getuid", lambda: uid + 1)
    else:
        (directory / "reader.env").unlink()
        directory.rmdir()
        directory.write_text("synthetic")
        directory.chmod(0o600)
    with pytest.raises(ContextConfigurationError):
        create_server(modules=())


@pytest.mark.parametrize("kind", ["directory", "fifo", "encoding"])
def test_reader_rejects_special_files_and_invalid_encoding(tmp_path, monkeypatch, kind):
    import os

    from kix_mcp_server.context import ContextConfigurationError

    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    file = directory / "reader.env"
    file.unlink()
    if kind == "directory":
        file.mkdir(mode=0o700)
    elif kind == "fifo":
        os.mkfifo(file, 0o600)
    else:
        file.write_bytes(b"\xff")
        file.chmod(0o600)
    with pytest.raises(ContextConfigurationError):
        KixSettings()


def test_context_directory_permissions_are_rechecked_before_read(tmp_path, monkeypatch):
    from kix_mcp_server.context import ContextConfigurationError

    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    create_server(modules=())
    directory.chmod(0o755)
    with pytest.raises(ContextConfigurationError):
        KixSettings()


def test_legacy_process_cannot_be_retargeted_without_restart(tmp_path, monkeypatch):
    create_server(modules=())
    directory = profile(tmp_path)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    assert "context" not in server_info().model_dump(mode="json")


async def test_context_stdio_diagnostics_work_without_reader_file(tmp_path):
    import sys

    from fastmcp.client.transports import StdioTransport

    directory = profile(tmp_path)
    (directory / "reader.env").unlink()
    transport = StdioTransport(
        command=sys.executable,
        args=["-m", "kix_mcp_server"],
        env={"KIX_MCP_MODULES": "[]", "KIX_MCP_CONTEXT_DIR": str(directory)},
        keep_alive=False,
    )
    async with Client(transport, timeout=15) as client:
        result = await client.call_tool("server_info", {})
        assert (
            not result.is_error
            and result.structured_content["context"]["context_id"] == "customer-a"
        )
        assert [t.name for t in await client.list_tools()] == ["server_info"]


def test_context_invalid_startup_is_redacted(tmp_path):
    import os
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-m", "kix_mcp_server"],
        env=dict(os.environ, KIX_MCP_CONTEXT_DIR="PRIVATE-relative"),
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 2 and result.stdout == ""
    assert "PRIVATE" not in result.stderr and "Traceback" not in result.stderr
    assert "Invalid private KIX research context directory" in result.stderr


def test_reader_accepts_comments_and_local_rotation_without_environment_fallback(
    tmp_path, monkeypatch
):
    directory = profile(tmp_path)
    file = directory / "reader.env"
    file.write_text("# private synthetic context\n\n" + file.read_text())
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    monkeypatch.setenv("KIX_PASSWORD", "wrong")
    first = KixSettings()
    assert first.password.get_secret_value() == "${PRIVATE_VAR}"
    file.write_text(file.read_text().replace("${PRIVATE_VAR}", "rotated-synthetic"))
    second = KixSettings()
    assert (
        second.username == first.username
        and second.password.get_secret_value() == "rotated-synthetic"
    )
    assert server_info().model_dump(mode="json")["context"]["context_id"] == "customer-a"


async def test_empty_profile_cannot_fall_back_to_valid_global_credentials(tmp_path, monkeypatch):
    directory = profile(tmp_path)
    (directory / "reader.env").write_text("")
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(directory))
    for key, value in dict(
        BASE_URL="https://wrong.example.invalid/api/v1", USERNAME="wrong", PASSWORD="wrong"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    async with Client(create_server(modules=("connection",))) as client:
        result = await client.call_tool("kix_check_connection", {})
        assert (
            not result.is_error and result.structured_content["status"] == "configuration_invalid"
        )
        assert all(c["status"] == "not_checked" for c in result.structured_content["checks"])
