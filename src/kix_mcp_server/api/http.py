"""Bounded JSON transport used by the API client and authentication layer."""

import errno
import json
import socket
import ssl
from typing import Any

import httpx

from kix_mcp_server.api.errors import KixError, KixHTTPError

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
HTML_DENIAL = "HTTP 403 with HTML; a proxy or web application firewall may be denying access."


def connection_error_message(error: BaseException) -> str:
    """Classify known causes without exposing exception text or addresses."""
    cause: BaseException | None = error
    while cause is not None:
        if isinstance(cause, socket.gaierror):
            return "KIX DNS resolution failed in this server process."
        if isinstance(cause, ssl.SSLError):
            return "KIX TLS verification or handshake failed."
        if isinstance(cause, PermissionError):
            return "The operating system denied network access to KIX."
        if isinstance(cause, ConnectionRefusedError):
            return "The connection was refused by the KIX endpoint."
        if isinstance(cause, OSError) and cause.errno in (errno.EHOSTUNREACH, errno.ENETUNREACH):
            return "No network route to KIX; check app local-network permission and routing."
        cause = cause.__cause__
    return "KIX connection failed; check DNS, TLS and connectivity."


async def request_json(
    client: httpx.AsyncClient,
    method: str,
    path: str,
    *,
    expected: int | tuple[int, ...] = 200,
    **kwargs: Any,
) -> dict[str, Any]:
    """Do not forward response bodies, redirects or low-level exception details."""
    try:
        async with client.stream(method, path, **kwargs) as response:
            if response.status_code not in ((expected,) if isinstance(expected, int) else expected):
                media_type = response.headers.get("content-type", "").split(";", 1)[0].strip()
                if response.status_code == 403 and media_type.lower() == "text/html":
                    raise KixHTTPError(HTML_DENIAL, 403)
                if response.status_code in (401, 403):
                    raise KixHTTPError(
                        "KIX authentication failed or permission was denied.", response.status_code
                    )
                if response.status_code == 404:
                    raise KixHTTPError(
                        "KIX resource not found or not visible to this user.", response.status_code
                    )
                raise KixError(f"Unexpected KIX HTTP status: {response.status_code}.")
            if response.status_code == 204:
                return {}
            encoding = response.headers.get("Content-Encoding", "identity").strip().lower()
            if encoding not in ("", "identity"):
                raise KixError("KIX response uses unsupported content encoding.")
            content = bytearray()
            async for chunk in response.aiter_bytes():
                if len(content) + len(chunk) > MAX_RESPONSE_BYTES:
                    raise KixError("KIX response exceeds the permitted size.")
                content.extend(chunk)
    except httpx.TimeoutException:
        raise KixError("KIX request timed out.") from None
    except httpx.RequestError as exc:
        raise KixError(connection_error_message(exc)) from None
    try:
        data = json.loads(content)
    except (ValueError, UnicodeError):
        raise KixError("KIX returned invalid JSON.") from None
    if not isinstance(data, dict):
        raise KixError("KIX returned an unexpected response structure.")
    return data
