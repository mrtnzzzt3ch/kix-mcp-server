"""Synthetic API contracts: no live KIX and no real credentials."""

import errno
import json
import socket
import ssl

import httpx
import pytest
from pydantic import ValidationError

from kix_mcp_server.api.client import TICKET_DETAIL_FIELDS, KixClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings


@pytest.fixture
def settings():
    return KixSettings(
        _env_file=None,
        base_url="https://kix.example.invalid/api/v1",
        username="synthetic-reader",
        password="synthetic-password",
    )


async def test_ticket_list_authenticates_reads_and_logs_out(settings):
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/auth"):
            assert json.loads(request.content) == {
                "UserLogin": "synthetic-reader",
                "Password": "synthetic-password",
                "UserType": "Agent",
            }
            return httpx.Response(201, json={"Token": "synthetic-token"})
        assert request.headers["Authorization"] == "Token synthetic-token"
        if request.method == "DELETE":
            assert request.url.path == "/api/v1/session"
            return httpx.Response(204)
        assert request.url.path == "/api/v1/tickets"
        assert request.url.params["limit"] == "2"
        assert request.url.params["offset"] == "0"
        return httpx.Response(
            200,
            json={
                "Ticket": [
                    {
                        "TicketID": 4,
                        "TicketNumber": "T4",
                        "Title": "Synthetic ticket",
                        "QueueID": 1,
                        "StateID": 1,
                        "PriorityID": 3,
                        "Queue": "Service Desk",
                        "State": "open",
                        "Priority": "normal",
                        "Private": "discard",
                    }
                ]
            },
        )

    async with KixClient(settings, transport=httpx.MockTransport(handler)) as client:
        result = await client.list_tickets(limit=2, offset=0)
    assert result.tickets[0].ticket_id == 4
    assert "Private" not in result.model_dump_json()
    assert result.count == 1
    assert result.limit == 2
    assert result.offset == 0
    assert [r.method for r in requests] == ["POST", "GET", "DELETE"]


@pytest.mark.parametrize(
    "url",
    [
        "http://kix.example.invalid/api/v1",
        "https://user:pass@kix.example.invalid/api/v1",
        "https://kix.example.invalid/api/v1?token=secret",
        "https://kix.example.invalid/api/v1#fragment",
        "https://kix.example.invalid/other",
    ],
)
def test_rejects_unsafe_or_wrong_base_url(url):
    with pytest.raises(ValidationError):
        KixSettings(_env_file=None, base_url=url, username="reader", password="synthetic")


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"Message": "synthetic-password"}),
        httpx.Response(302, headers={"Location": "https://external.invalid"}),
        httpx.Response(201, json={}),
        httpx.Response(201, json={"Token": ""}),
        httpx.Response(201, json={"Token": "bad\r\nHeader"}),
        httpx.Response(201, text="not json"),
    ],
)
async def test_auth_failure_is_sanitized_and_not_retried(settings, response):
    requests = []

    def handler(request):
        requests.append(request)
        return response

    with pytest.raises(KixError) as error:
        async with KixClient(settings, transport=httpx.MockTransport(handler)):
            pytest.fail("Invalid authentication must not open a session")
    assert "synthetic-password" not in str(error.value)
    assert len(requests) == 1


TICKET = {
    "TicketID": 4,
    "TicketNumber": "T4",
    "Title": "Synthetic ticket",
    "QueueID": 1,
    "StateID": 1,
    "PriorityID": 3,
    "Queue": "Service Desk",
    "State": "open",
    "Priority": "normal",
}


def api_transport(response=None, *, failure=None, logout_failure=False):
    """Return synthetic API and captured requests, never patch the production behavior."""
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path == "/api/v1/auth":
            return httpx.Response(201, json={"Token": "synthetic-token"})
        if request.method == "DELETE":
            return httpx.Response(500 if logout_failure else 204)
        if failure is not None:
            raise failure
        return response if response is not None else httpx.Response(200, json={"Ticket": TICKET})

    return httpx.MockTransport(handler), requests


async def test_get_ticket_projects_fields_and_uses_internal_id(settings):
    transport, requests = api_transport()
    async with KixClient(settings, transport=transport) as client:
        ticket = await client.get_ticket(4)
    assert ticket.ticket_number == "T4"
    assert requests[1].url.path == "/api/v1/tickets/4"
    assert requests[1].url.params["fields"] == (TICKET_DETAIL_FIELDS)
    assert requests[-1].url.path == "/api/v1/session"


@pytest.mark.parametrize(
    "response, message",
    [
        (httpx.Response(401), "permission"),
        (httpx.Response(403), "permission"),
        (httpx.Response(404), "not found"),
        (httpx.Response(500, text="synthetic-token"), "500"),
        (httpx.Response(302, headers={"Location": "https://external.invalid"}), "302"),
        (httpx.Response(200, content=b"\xff"), "JSON"),
        (httpx.Response(200, json=[]), "structure"),
        (httpx.Response(200, json={}), "invalid ticket"),
        (httpx.Response(200, json={"Ticket": []}), "invalid ticket"),
        (httpx.Response(200, json={"Ticket": {**TICKET, "TicketID": 5}}), "different ticket"),
        (httpx.Response(200, content=b"x" * (2 * 1024 * 1024 + 1)), "size"),
    ],
)
async def test_read_errors_are_safe_and_session_is_closed(settings, response, message):
    transport, requests = api_transport(response)
    with pytest.raises(KixError, match=message) as error:
        async with KixClient(settings, transport=transport) as client:
            await client.get_ticket(4)
    assert "synthetic-token" not in str(error.value)
    assert [r.method for r in requests] == ["POST", "GET", "DELETE"]
    assert client._http.is_closed
    assert client._token is None


@pytest.mark.parametrize(
    "failure, message",
    [
        (httpx.ReadTimeout("synthetic-password"), "timed out"),
        (httpx.ConnectError("synthetic-password"), "connection failed"),
    ],
)
async def test_transport_errors_do_not_expose_details(settings, failure, message):
    transport, requests = api_transport(failure=failure)
    with pytest.raises(KixError, match=message) as error:
        async with KixClient(settings, transport=transport) as client:
            await client.get_ticket(4)
    assert "synthetic-password" not in str(error.value)
    assert len(requests) == 3


async def test_logout_failure_warns_without_hiding_success(settings, caplog):
    transport, requests = api_transport(logout_failure=True)
    async with KixClient(settings, transport=transport) as client:
        assert (await client.get_ticket(4)).ticket_id == 4
    assert client._http.is_closed
    assert "cleanup failed" in caplog.text
    assert "synthetic-token" not in caplog.text
    assert len(requests) == 3


async def test_logout_failure_does_not_mask_original_error(settings):
    transport, _ = api_transport(httpx.Response(404), logout_failure=True)
    with pytest.raises(KixError, match="not found"):
        async with KixClient(settings, transport=transport) as client:
            await client.get_ticket(4)


async def test_empty_page(settings):
    transport, _ = api_transport(httpx.Response(200, json={"Ticket": []}))
    async with KixClient(settings, transport=transport) as client:
        page = await client.list_tickets(offset=10)
    assert page.tickets == []
    assert page.count == 0
    assert page.offset == 10


@pytest.mark.parametrize(
    "body, message",
    [
        ({}, "invalid ticket list"),
        ({"Ticket": {}}, "invalid ticket list"),
        ({"Ticket": [TICKET, TICKET]}, "more tickets"),
        ({"Ticket": [{**TICKET, "TicketID": True}]}, "invalid ticket list"),
        ({"Ticket": [{**TICKET, "Title": "x" * 4097}]}, "invalid ticket list"),
        ({"Ticket": [TICKET] * 101}, "invalid ticket list"),
    ],
)
async def test_invalid_or_excessive_pages_are_rejected(settings, body, message):
    transport, _ = api_transport(httpx.Response(200, json=body))
    with pytest.raises(KixError, match=message):
        async with KixClient(settings, transport=transport) as client:
            await client.list_tickets(limit=1)


@pytest.mark.parametrize("limit, offset", [(0, 0), (101, 0), (1, -1), (True, 0), (1, False)])
async def test_invalid_pagination_makes_no_ticket_request(settings, limit, offset):
    transport, requests = api_transport()
    with pytest.raises(KixError, match="limit"):
        async with KixClient(settings, transport=transport) as client:
            await client.list_tickets(limit=limit, offset=offset)
    assert [r.method for r in requests] == ["POST", "DELETE"]


@pytest.mark.parametrize("ticket_id", [0, -1, True, "../auth"])
async def test_invalid_ticket_id_makes_no_ticket_request(settings, ticket_id):
    transport, requests = api_transport()
    with pytest.raises(KixError, match="ticket ID"):
        async with KixClient(settings, transport=transport) as client:
            await client.get_ticket(ticket_id)
    assert [r.method for r in requests] == ["POST", "DELETE"]


async def test_using_client_without_session_fails_locally(settings):
    transport, requests = api_transport()
    client = KixClient(settings, transport=transport)
    with pytest.raises(KixError, match="not active"):
        await client.get_ticket(4)
    await client.__aexit__()
    assert requests == []


@pytest.mark.parametrize("username", [" ", " reader", "reader\n"])
def test_rejects_invalid_usernames(username):
    with pytest.raises(ValidationError):
        KixSettings(
            _env_file=None,
            base_url="https://kix.example.invalid/api/v1",
            username=username,
            password="synthetic",
        )


@pytest.mark.parametrize("timeout", [0, 61, float("nan"), float("inf")])
def test_timeout_is_bounded(settings, timeout):
    with pytest.raises(ValidationError):
        KixSettings(_env_file=None, **{**settings.model_dump(), "timeout": timeout})


def test_dotenv_loading_environment_precedence_and_secret_redaction(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text(
        "KIX_BASE_URL=https://kix.example.invalid/api/v1/\n"
        "KIX_USERNAME=synthetic-reader\nKIX_PASSWORD=synthetic-password\n"
    )
    monkeypatch.setenv("KIX_USERNAME", "override-reader")
    settings = KixSettings()
    assert settings.username == "override-reader"
    assert settings.password.get_secret_value() == "synthetic-password"
    assert "synthetic-password" not in repr(settings)
    assert "synthetic-password" not in settings.model_dump_json()


def test_missing_or_blank_password_fails(tmp_path):
    with pytest.raises(ValidationError):
        KixSettings()
    with pytest.raises(ValidationError):
        KixSettings(
            _env_file=None,
            base_url="https://kix.example.invalid/api/v1",
            username="reader",
            password="",
        )


@pytest.mark.parametrize(
    "cause, message",
    [
        (socket.gaierror(-2, "sensitive hostname"), "DNS resolution failed"),
        (ssl.SSLCertVerificationError("sensitive certificate"), "TLS verification"),
        (PermissionError(13, "sensitive path"), "denied network access"),
        (OSError(errno.EHOSTUNREACH, "sensitive address"), "route to KIX"),
        (ConnectionRefusedError(61, "sensitive address"), "connection was refused"),
    ],
)
async def test_connection_failures_report_safe_categories(settings, cause, message):
    failure = httpx.ConnectError("synthetic-password")
    failure.__cause__ = cause
    transport, _ = api_transport(failure=failure)
    with pytest.raises(KixError, match=message) as error:
        async with KixClient(settings, transport=transport) as client:
            await client.get_ticket(4)
    assert "sensitive" not in str(error.value)
    assert "synthetic-password" not in str(error.value)


async def test_compressed_response_is_rejected_before_reading_body(settings):
    consumed = []

    class CompressedStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            consumed.append(True)
            # Deliberately never reached: compressed bytes must not be decompressed.
            yield b"compressed-payload"

    def handler(request):
        assert request.headers["Accept-Encoding"] == "identity"
        return httpx.Response(201, headers={"Content-Encoding": "gzip"}, stream=CompressedStream())

    with pytest.raises(KixError, match="content encoding"):
        async with KixClient(settings, transport=httpx.MockTransport(handler)):
            pytest.fail("Compressed authentication must not open a session")
    assert consumed == []
