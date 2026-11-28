"""Connection diagnostics: one session, minimal safe probes, explicit partial evidence."""

import asyncio
import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server

PROBES = {
    "tickets": ("Ticket", "TicketID"),
    "cmdb/configitems": ("ConfigItem", "ConfigItemID"),
    "contacts": ("Contact", "ID"),
    "organisations": ("Organisation", "ID"),
    "system/faq/categories": ("FAQCategory", "ID"),
}


@pytest.fixture
def diagnostics(monkeypatch):
    from kix_mcp_server.api.connection import ConnectionClient

    state = dict(requests=[], status={}, body={}, sleep_route=None)

    async def handler(r):
        state["requests"].append(r)
        route = r.url.path.removeprefix("/api/v1/")
        if route == state["sleep_route"]:
            await asyncio.sleep(0.1)
        if route in state["status"]:
            return httpx.Response(state["status"][route], json={})
        if route == "auth":
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        root, key = PROBES[route]
        return httpx.Response(
            200,
            json=state["body"].get(
                route, {root: [{key: 1, "Name": "PRIVATE", "Password": "PRIVATE"}]}
            ),
        )

    reader = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=reader):
        return ConnectionClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.connection.ConnectionClient", factory)
    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    return state, factory


async def test_discovery_and_minimal_single_session_probe(diagnostics):
    state, _ = diagnostics
    async with Client(create_server()) as c:
        tools = {t.name: t for t in await c.list_tools()}
        assert "kix_check_connection" in tools
        assert tools["kix_check_connection"].annotations.readOnlyHint is False
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "ok" and p["authenticated"]
    assert p["api_host"] == "example.invalid"
    assert all(x["status"] == "endpoint_ok" and x["sample_available"] for x in p["checks"])
    assert "PRIVATE" not in json.dumps(p) and "synthetic" not in json.dumps(p)
    req = state["requests"]
    assert sum(r.method == "POST" for r in req) == sum(r.method == "DELETE" for r in req) == 1
    gets = [r for r in req if r.method == "GET"]
    assert len(gets) == 5
    assert [r.url.path.removeprefix("/api/v1/") for r in gets] == list(PROBES)
    for r in gets:
        root, key = PROBES[r.url.path.removeprefix("/api/v1/")]
        assert r.url.params["fields"] == root + "." + key
        assert r.url.params["limit"] == "1" and r.url.params["offset"] == "0"
        assert not r.url.params.get("include")
    assert not any("/faq/articles" in r.url.path or "/links" in r.url.path for r in gets)


async def test_empty_page_is_endpoint_evidence_only(diagnostics):
    state, _ = diagnostics
    state["body"]["tickets"] = {"Ticket": []}
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "ok" and p["checks"][0]["sample_available"] is False
    assert p["checks"][0]["status"] == "endpoint_ok"


@pytest.mark.parametrize(
    "status,expected", [(403, "forbidden"), (404, "not_available"), (500, "error")]
)
async def test_partial_endpoint_failures_do_not_prevent_other_checks(diagnostics, status, expected):
    state, _ = diagnostics
    state["status"]["contacts"] = status
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "partial" and p["authenticated"]
    assert p["checks"][2]["status"] == expected
    assert p["checks"][-1]["status"] == "endpoint_ok"
    assert "PRIVATE" not in json.dumps(p)


async def test_session_loss_stops_probes_and_reports_not_checked(diagnostics):
    state, _ = diagnostics
    state["status"]["contacts"] = 401
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "authentication_failed" and not p["authenticated"]
    assert p["checks"][2]["status"] == "authentication_failed"
    assert all(x["status"] == "not_checked" for x in p["checks"][3:])
    assert not any(r.url.path.endswith("/organisations") for r in state["requests"])


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"Ticket": {}},
        {"Ticket": [{"TicketID": True}]},
        {"Ticket": [{"TicketID": 0}]},
        {"Ticket": [{"TicketID": 1}, {"TicketID": 2}]},
        {"Ticket": [{}]},
        {"Ticket": [[]]},
    ],
)
async def test_malformed_pages_classified_without_payload_echo(diagnostics, body):
    state, _ = diagnostics
    state["body"]["tickets"] = body
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "partial" and p["checks"][0]["status"] == "invalid_response"
    assert p["checks"][-1]["status"] == "endpoint_ok"


@pytest.mark.parametrize("status", [401, 403, 500])
async def test_auth_failure_has_no_probe_or_logout(diagnostics, status):
    state, _ = diagnostics
    state["status"]["auth"] = status
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "connection_failed" and not p["authenticated"]
    assert all(x["status"] == "not_checked" for x in p["checks"])
    assert len(state["requests"]) == 1
    assert "PRIVATE" not in json.dumps(p)


async def test_missing_configuration_returns_structured_local_error():
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "configuration_invalid" and p["api_host"] is None
    assert not p["authenticated"] and all(x["status"] == "not_checked" for x in p["checks"])


async def test_budget_stops_probes_but_allows_logout(diagnostics, monkeypatch):
    state, _ = diagnostics
    state["sleep_route"] = "tickets"
    monkeypatch.setattr("kix_mcp_server.api.connection.PROBE_BUDGET_SECONDS", 0.01)
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "partial" and p["checks"][0]["status"] == "deadline_exceeded"
    assert all(x["status"] == "not_checked" for x in p["checks"][1:])
    assert state["requests"][-1].method == "DELETE"


async def test_dns_failure_is_redacted(monkeypatch):
    from kix_mcp_server.api.errors import KixError

    class Fail:
        async def __aenter__(self):
            raise KixError("KIX DNS resolution failed in this server process.")

        async def __aexit__(self, *a):
            pass

    monkeypatch.setenv("KIX_BASE_URL", "https://example.invalid/api/v1")
    monkeypatch.setenv("KIX_USERNAME", "reader")
    monkeypatch.setenv("KIX_PASSWORD", "PRIVATE")
    monkeypatch.setattr("kix_mcp_server.tools.connection.ConnectionClient", lambda s: Fail())
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "connection_failed" and "DNS" in p["message"]
    assert "PRIVATE" not in json.dumps(p)


async def test_typed_nonstandard_http_failure_remains_partial(diagnostics, monkeypatch):
    from kix_mcp_server.api.errors import KixHTTPError

    async def fail(*a, **kw):
        raise KixHTTPError("Controlled HTTP failure.", 429)

    monkeypatch.setattr("kix_mcp_server.api.connection.request_json", fail)
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "partial"
    assert all(x["status"] == "error" and x["http_status"] == 429 for x in p["checks"])


async def test_local_transport_setup_failure_redacted(diagnostics, monkeypatch):
    def fail(*a, **kw):
        raise OSError("PRIVATE")

    monkeypatch.setattr("kix_mcp_server.tools.connection.ConnectionClient", fail)
    async with Client(create_server()) as c:
        p = (await c.call_tool("kix_check_connection", {})).structured_content
    assert p["status"] == "connection_failed" and "PRIVATE" not in json.dumps(p)
