"""HTTPS/session lifecycle shared without ticket-domain dependencies."""

import logging

import httpx
from pydantic import SecretStr

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.auth.session import login, logout
from kix_mcp_server.config import KixSettings

logger = logging.getLogger(__name__)


class SessionClient:
    def __init__(self, settings: KixSettings, *, transport: httpx.AsyncBaseTransport | None = None):
        self._settings = settings
        self.cleanup_failed = False
        self._token: SecretStr | None = None
        self._http = httpx.AsyncClient(
            base_url=str(settings.base_url).rstrip("/") + "/",
            timeout=httpx.Timeout(settings.timeout),
            verify=True,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
            headers={"Accept": "application/json", "Accept-Encoding": "identity"},
        )

    async def __aenter__(self) -> "SessionClient":
        try:
            self._token = await login(self._http, self._settings)
        except BaseException:
            await self._http.aclose()
            raise
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        try:
            if self._token is not None:
                try:
                    await logout(self._http, self._token)
                except KixError:
                    self.cleanup_failed = True
                    logger.warning("KIX session cleanup failed; server-side expiry is required.")
        finally:
            self._token = None
            await self._http.aclose()

    def _headers(self) -> dict[str, str]:
        if self._token is None:
            raise KixError("KIX session is not active.")
        return {"Authorization": f"Token {self._token.get_secret_value()}"}
