import json

import httpx
import pytest

from kix_mcp_server.cmdb_intake import main


def test_setup_check_starts_installed_stdio_without_network(monkeypatch, capsys):
    monkeypatch.setenv("KIX_BASE_URL", "https://example.invalid/api/v1")
    assert main(["check-setup"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "local_ready"
    assert report["stdio"]["status"] == "ready"
    assert report["connection"]["status"] == "not_checked"


def test_invalid_profile_stops_before_stdio_and_does_not_echo_input(tmp_path, capsys):
    path = tmp_path / "cmdb.json"
    path.write_text('{"password": "do-not-echo"}')
    path.chmod(0o600)
    assert main(["check-setup", "--profile", str(path), "--live"]) == 2
    captured = capsys.readouterr()
    assert json.loads(captured.out)["status"] == "invalid_profile"
    assert "do-not-echo" not in captured.out + captured.err


@pytest.mark.parametrize("status", [401, 403])
async def test_html_denial_is_flagged_only_for_403_and_omits_raw_page(status):
    from kix_mcp_server.api.errors import KixHTTPError
    from kix_mcp_server.api.http import request_json

    transport = httpx.MockTransport(
        lambda req: httpx.Response(
            status, headers={"Content-Type": "text/html; charset=utf-8"}, text="private page"
        )
    )
    async with httpx.AsyncClient(base_url="https://example.invalid", transport=transport) as client:
        with pytest.raises(KixHTTPError) as caught:
            await request_json(client, "GET", "tickets")
    assert ("HTML" in str(caught.value)) == (status == 403)
    assert "private page" not in str(caught.value)


@pytest.fixture
def native_profile(tmp_path):
    profile = tmp_path / "cmdb.json"
    profile.write_text('{"schema_version":1,"base_url":"https://example.invalid/api/v1"}')
    profile.chmod(0o600)
    return profile


def test_setup_check_combines_valid_profile_with_real_stdio(native_profile, monkeypatch, capsys):
    monkeypatch.setenv("KIX_CMDB_PROFILE", str(native_profile))
    assert main(["check-setup"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["profile"] == {"status": "valid", "class_count": 0}
    assert report["stdio"]["transport"] == "stdio"


def test_live_check_without_reader_reports_configuration_failure(capsys):
    assert main(["check-setup", "--live"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["stdio"]["status"] == "ready"
    assert report["connection"]["status"] == "configuration_invalid"


def test_profile_mismatch_avoids_live_access(native_profile, monkeypatch, capsys):
    monkeypatch.setenv("KIX_BASE_URL", "https://other.example.invalid/api/v1")
    monkeypatch.setenv("KIX_USERNAME", "synthetic-reader")
    monkeypatch.setenv("KIX_PASSWORD", "synthetic-secret")
    assert main(["check-setup", "--profile", str(native_profile), "--live"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "invalid_profile"
    assert report["connection"]["status"] == "not_checked"


def test_profile_without_reader_creds_is_actionable(native_profile, capsys):
    assert main(["check-setup", "--profile", str(native_profile), "--live"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "reader_configuration_invalid"


def test_setup_check_redacts_stdio_start_failure(monkeypatch, capsys):
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", "private-relative-context")
    assert main(["check-setup"]) == 2
    capture = capsys.readouterr()
    assert json.loads(capture.out)["status"] == "stdio_failed"
    assert "private-relative-context" not in capture.out + capture.err


def test_setup_check_refuses_two_native_profile_modes(
    native_profile, tmp_path, monkeypatch, capsys
):
    context = tmp_path / "research"
    context.mkdir(mode=0o700)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(context))
    assert main(["check-setup", "--profile", str(native_profile)]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid_profile"


def test_setup_check_reports_redacted_diagnostic_failure(monkeypatch, capsys):
    from fastmcp import Client
    from fastmcp.exceptions import ToolError

    original = Client.call_tool

    async def unavailable(self, name, *args, **kwargs):
        if name == "kix_check_connection":
            raise ToolError("private diagnostic detail")
        return await original(self, name, *args, **kwargs)

    monkeypatch.setattr(Client, "call_tool", unavailable)
    assert main(["check-setup", "--live"]) == 2
    capture = capsys.readouterr()
    assert json.loads(capture.out)["status"] == "diagnostic_failed"
    assert "private diagnostic detail" not in capture.out + capture.err


@pytest.mark.parametrize("blocked", [False, True])
def test_live_report_focuses_on_ticket_and_assets(native_profile, monkeypatch, capsys, blocked):
    from kix_mcp_server import setup_check
    from kix_mcp_server.api.http import HTML_DENIAL
    from kix_mcp_server.models.connection import ConnectionReport, EndpointCheck

    monkeypatch.setenv("KIX_BASE_URL", "https://example.invalid/api/v1")
    monkeypatch.setenv("KIX_USERNAME", "synthetic-reader")
    monkeypatch.setenv("KIX_PASSWORD", "synthetic-secret")

    async def stdio(report, env, live):
        assert live and env["KIX_BASE_URL"] == "https://example.invalid/api/v1"
        assert env["KIX_CMDB_PROFILE"] == str(native_profile)
        return ConnectionReport(
            status="partial",
            authenticated=True,
            checks=[
                EndpointCheck(name="tickets", status="endpoint_ok"),
                EndpointCheck(
                    name="assets",
                    status="forbidden" if blocked else "endpoint_ok",
                    message=HTML_DENIAL if blocked else None,
                ),
                EndpointCheck(name="contacts", status="forbidden"),
            ],
        )

    monkeypatch.setattr(setup_check, "probe_stdio", stdio)
    assert main(["check-setup", "--profile", str(native_profile), "--live"]) == (
        2 if blocked else 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == ("possible_http_gateway_denial" if blocked else "read_ready")


@pytest.mark.parametrize("modules", ["not-json", '["tickets"]'])
def test_setup_does_not_mask_module_configuration(monkeypatch, capsys, modules):
    monkeypatch.setenv("KIX_MCP_MODULES", modules)
    assert main(["check-setup", "--live"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "module_configuration_invalid"


def test_invalid_relative_environment_profile_is_not_silently_resolved(
    native_profile, monkeypatch, capsys
):
    monkeypatch.setenv("KIX_CMDB_PROFILE", native_profile.name)
    assert main(["check-setup"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid_profile"


def test_setup_redacts_malformed_dotenv(native_profile, capsys):
    native_profile.with_name(".env").write_bytes(b"\xff")
    assert main(["check-setup", "--profile", str(native_profile), "--live"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "reader_configuration_invalid"


@pytest.mark.parametrize("authenticated", [False, True])
def test_setup_keeps_gateway_hint_and_cleanup_warning_after_core_reads(
    monkeypatch, capsys, authenticated
):
    from kix_mcp_server import setup_check
    from kix_mcp_server.api.http import HTML_DENIAL
    from kix_mcp_server.models.connection import ConnectionReport, EndpointCheck

    monkeypatch.setenv("KIX_WRITE_PASSWORD", "unneeded-writer-secret")
    monkeypatch.setenv("UNRELATED_TOKEN", "unneeded-token")

    async def stdio(report, env, live):
        assert "KIX_WRITE_PASSWORD" not in env and "UNRELATED_TOKEN" not in env
        assert live
        return ConnectionReport(
            status="partial" if authenticated else "authentication_failed",
            authenticated=authenticated,
            session_cleanup_failed=True,
            checks=[
                EndpointCheck(name="tickets", status="endpoint_ok"),
                EndpointCheck(name="assets", status="endpoint_ok"),
                EndpointCheck(name="contacts", status="forbidden", message=HTML_DENIAL),
            ],
        )

    monkeypatch.setattr(setup_check, "probe_stdio", stdio)
    assert main(["check-setup", "--live"]) == (0 if authenticated else 2)
    report = json.loads(capsys.readouterr().out)
    assert report["connection"]["hint"] == "possible_http_gateway_denial"
    assert report["connection"]["warning"] == "session_cleanup_failed"
    assert (report["status"] == "read_ready") is authenticated
