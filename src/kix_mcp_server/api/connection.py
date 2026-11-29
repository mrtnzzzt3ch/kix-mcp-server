"""Five fixed ID-only collection probes sharing one session and a probe deadline."""

import asyncio

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.models.connection import EndpointCheck

PROBE_BUDGET_SECONDS = 30
PROBES = (
    ("tickets", "tickets", "Ticket", "TicketID"),
    ("assets", "cmdb/configitems", "ConfigItem", "ConfigItemID"),
    ("contacts", "contacts", "Contact", "ID"),
    ("organisations", "organisations", "Organisation", "ID"),
    ("faq_categories", "system/faq/categories", "FAQCategory", "ID"),
)


def unchecked() -> list[EndpointCheck]:
    return [EndpointCheck(name=name) for name, _, _, _ in PROBES]


class ConnectionClient(SessionClient):
    async def check_endpoints(self) -> list[EndpointCheck]:
        checks = unchecked()
        deadline = asyncio.get_running_loop().time() + PROBE_BUDGET_SECONDS
        for index, (name, path, root, key) in enumerate(PROBES):
            try:
                async with asyncio.timeout_at(deadline):
                    data = await request_json(
                        self._http,
                        "GET",
                        path,
                        headers=self._headers(),
                        params={"fields": root + "." + key, "limit": 1, "offset": 0},
                    )
            except TimeoutError:
                checks[index] = EndpointCheck(
                    name=name,
                    status="deadline_exceeded",
                    message="Diagnostic probe budget exhausted; remaining probes not checked.",
                )
                break
            except KixHTTPError as error:
                status = {401: "authentication_failed", 403: "forbidden", 404: "not_available"}.get(
                    error.status_code, "error"
                )
                checks[index] = EndpointCheck(
                    name=name, status=status, http_status=error.status_code, message=str(error)
                )
                if error.status_code == 401:
                    break
            except KixError as error:
                checks[index] = EndpointCheck(name=name, status="error", message=str(error))
            else:
                raw = data.get(root)
                valid = (
                    isinstance(raw, list)
                    and len(raw) <= 1
                    and all(
                        isinstance(item, dict) and type(item.get(key)) is int and item[key] > 0
                        for item in raw
                    )
                )
                checks[index] = EndpointCheck(
                    name=name,
                    status="endpoint_ok" if valid else "invalid_response",
                    http_status=200,
                    sample_available=bool(raw) if valid else None,
                    message=None if valid else "Invalid ID-only collection response.",
                )
        return checks
