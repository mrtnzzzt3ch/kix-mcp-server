"""Desktop configuration is a sealed research reader, never an inherited writer."""

import json

import pytest
from fastmcp import Client

from kix_mcp_server.config import KixSettings
from kix_mcp_server.context import ContextConfigurationError, get_context
from kix_mcp_server.desktop import bootstrap, main
from kix_mcp_server.tools.diagnostics import server_info


def configure(monkeypatch):
    for key, value in {
        "CONTEXT": "lab-one",
        "BASE_URL": "https://lab.example.invalid/api/v1",
        "USERNAME": "desktop-reader",
        "PASSWORD": "PRIVATE-password-${literal}",
    }.items():
        monkeypatch.setenv("KIX_DESKTOP_" + key, value)


def test_sealed_reader_ignores_all_other_sources_and_removes_host_secrets(monkeypatch, tmp_path):
    configure(monkeypatch)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", "/nonexistent/foreign")
    monkeypatch.setenv("KIX_USERNAME", "foreign")
    monkeypatch.setenv("KIX_PASSWORD", "foreign")
    (tmp_path / ".env").write_text("KIX_USERNAME=foreign\nKIX_PASSWORD=foreign")
    before = sorted(tmp_path.iterdir())
    server = bootstrap()
    assert server is not None
    assert get_context().context_id == "lab-one"
    assert get_context().directory is None
    settings = KixSettings()
    assert settings.username == "desktop-reader"
    assert settings.password.get_secret_value() == "PRIVATE-password-${literal}"
    assert settings.base_url.host == "lab.example.invalid"
    assert sorted(tmp_path.iterdir()) == before
    import os

    assert not any(k.startswith("KIX_DESKTOP_") for k in os.environ)
    assert "PRIVATE" not in repr(get_context())
    assert "PRIVATE" not in json.dumps(server_info().model_dump(mode="json"))
    monkeypatch.setenv("KIX_DESKTOP_CONTEXT", "other")
    with pytest.raises(ContextConfigurationError):
        bootstrap()
    assert KixSettings().username == "desktop-reader"


async def test_desktop_discovery_and_local_tool_with_inherited_bad_module_selection(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("KIX_MCP_MODULES", "PRIVATE-invalid")
    async with Client(bootstrap()) as client:
        names = {t.name for t in await client.list_tools()}
        assert {"server_info", "kix_list_assets", "kix_search_tickets", "kix_get_contact"} <= names
        assert not any("prepare" in n or "create" in n or "update" in n for n in names)
        assert "kix_get_faq_article" not in names
        assert "kix_list_ticket_article_attachments" not in names
        result = await client.call_tool("server_info", {})
        assert result.data.context.context_id == "lab-one"


@pytest.mark.parametrize("context", ["", "../other", "PRIVATE secret", "x" * 65])
def test_bad_context_redacted(monkeypatch, context):
    configure(monkeypatch)
    monkeypatch.setenv("KIX_DESKTOP_CONTEXT", context)
    with pytest.raises(ContextConfigurationError, match="Invalid desktop") as exc:
        bootstrap()
    assert "PRIVATE" not in str(exc.value)


def test_late_desktop_activation_cannot_replace_bound_default(monkeypatch):
    assert get_context() is None
    configure(monkeypatch)
    with pytest.raises(ContextConfigurationError, match="already bound"):
        bootstrap()


@pytest.mark.parametrize("field", ["PASSWORD", "USERNAME", "BASE_URL"])
async def test_missing_reader_data_fails_at_tool_without_fallback(monkeypatch, field):
    configure(monkeypatch)
    monkeypatch.delenv("KIX_DESKTOP_" + field)
    monkeypatch.setenv("KIX_" + field, "PRIVATE-fallback")
    async with Client(bootstrap()) as client:
        result = await client.call_tool("kix_list_tickets", {}, raise_on_error=False)
        assert result.is_error
        assert "PRIVATE" not in result.content[0].text


def test_all_non_reader_policies_blocked_even_with_inherited_optins(monkeypatch):
    from kix_mcp_server.attachment_config import AttachmentPolicy
    from kix_mcp_server.faq_config import FAQPolicy
    from kix_mcp_server.seed.config import SeedSettings
    from kix_mcp_server.writes.config import WriteSettings

    configure(monkeypatch)
    for key in ("KIX_WRITE_ENABLED", "KIX_FAQ_ENABLED", "KIX_ATTACHMENTS_ENABLED"):
        monkeypatch.setenv(key, "true")
    bootstrap()
    for cls in (AttachmentPolicy, FAQPolicy, SeedSettings, WriteSettings):
        with pytest.raises(Exception, match="disabled in research"):
            cls()


def test_main_serves_stdio_only(monkeypatch):
    configure(monkeypatch)
    called = []
    from fastmcp import FastMCP

    monkeypatch.setattr(FastMCP, "run", lambda self, **kwargs: called.append(kwargs))
    main()
    assert called == [{"transport": "stdio", "show_banner": False}]


def test_main_error_is_static_stderr(monkeypatch, capsys):
    monkeypatch.setenv("KIX_DESKTOP_CONTEXT", "PRIVATE invalid")
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    output = capsys.readouterr()
    assert output.out == "" and "Invalid desktop" in output.err and "PRIVATE" not in output.err


def test_default_context_and_independent_reader_values(monkeypatch):
    configure(monkeypatch)
    monkeypatch.delenv("KIX_DESKTOP_CONTEXT")
    bootstrap()
    from kix_mcp_server.context_config import reader_values

    first = reader_values(get_context())
    first["kix_username"] = "changed"
    assert server_info().context.context_id == "desktop"
    assert KixSettings().username == "desktop-reader"


async def test_bad_url_is_lazily_rejected_without_network_or_fallback(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("KIX_DESKTOP_BASE_URL", "http://PRIVATE.invalid/wrong")
    async with Client(bootstrap()) as client:
        result = await client.call_tool("kix_list_tickets", {}, raise_on_error=False)
        assert result.is_error and "PRIVATE" not in result.content[0].text


async def test_desktop_ticket_call_authenticates_only_captured_reader(monkeypatch):
    import httpx

    from kix_mcp_server.api.client import KixClient

    configure(monkeypatch)
    seen = []

    def handle(request):
        seen.append((request.method, request.url.host, request.url.path))
        if request.method == "POST":
            assert json.loads(request.content)["UserLogin"] == "desktop-reader"
            assert json.loads(request.content)["Password"] == "PRIVATE-password-${literal}"
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json={"Ticket": []})

    original = KixClient.__init__
    monkeypatch.setattr(
        KixClient,
        "__init__",
        lambda self, settings: original(self, settings, transport=httpx.MockTransport(handle)),
    )
    async with Client(bootstrap()) as client:
        result = await client.call_tool("kix_list_tickets", {"limit": 5})
        assert result.structured_content["tickets"] == []
    assert seen == [
        ("POST", "lab.example.invalid", "/api/v1/auth"),
        ("GET", "lab.example.invalid", "/api/v1/tickets"),
        ("DELETE", "lab.example.invalid", "/api/v1/session"),
    ]
