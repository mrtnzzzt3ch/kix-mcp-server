"""Four fixed ticket catalog GETs, no includes, filters or free catalog paths."""

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.api.state import positive_id
from kix_mcp_server.models.ticket_catalogs import (
    TicketCatalog,
    TicketCatalogEntry,
    TicketCatalogs,
)

PAGE_SIZE = 100
# result key: (route, envelope, ID field, name field)
CATALOGS = {
    "queues": ("system/ticket/queues", "Queue", "QueueID", "Fullname"),
    "states": ("system/ticket/states", "TicketState", "ID", "Name"),
    "priorities": ("system/ticket/priorities", "Priority", "ID", "Name"),
    "types": ("system/ticket/types", "TicketType", "ID", "Name"),
}


class TicketCatalogClient(SessionClient):
    async def list_catalogs(self, *, offset: int = 0) -> TicketCatalogs:
        if type(offset) is not int or offset < 0:
            raise KixError("Expected offset >=0.")
        pages: dict[str, TicketCatalog] = {}
        denied: KixHTTPError | None = None
        for key in CATALOGS:
            try:
                pages[key] = await self._catalog(key, offset)
            except KixHTTPError as error:
                if error.status_code not in (403, 404):
                    raise
                denied = error
                right = f"READ on /{CATALOGS[key][0]}" if error.status_code == 403 else None
                pages[key] = TicketCatalog(
                    status="unavailable", entries=[], has_more=False, missing_right=right
                )
        if denied and all(page.status == "unavailable" for page in pages.values()):
            if all(page.missing_right for page in pages.values()):
                routes = ", ".join(f"/{route}" for route, *_ in CATALOGS.values())
                raise KixError(
                    "KIX denied all ticket catalogs. The reader account needs "
                    f"READ on /system/ticket, {routes} (docs/kix-account-setup.md)."
                )
            raise denied
        return TicketCatalogs(**pages, offset=offset)

    async def _catalog(self, key: str, offset: int) -> TicketCatalog:
        route, envelope, id_field, name_field = CATALOGS[key]
        data = await request_json(
            self._http,
            "GET",
            route,
            headers=self._headers(),
            params={
                # One extra entry shows whether another page exists.
                "limit": PAGE_SIZE + 1,
                "offset": offset,
                "fields": ",".join(f"{envelope}.{f}" for f in (id_field, name_field, "ValidID")),
                "sort": f"{envelope}.{id_field}:numeric",
            },
        )
        items = data.get(envelope)
        if not isinstance(items, list) or len(items) > PAGE_SIZE + 1:
            raise KixError("KIX returned an invalid ticket catalog page.")
        try:
            entries = [
                TicketCatalogEntry(
                    id=positive_id(item.get(id_field)),
                    name=item.get(name_field),
                    valid_id=item.get("ValidID"),
                )
                for item in items
                if isinstance(item, dict)
            ]
        except ValidationError:
            raise KixError("KIX returned an invalid ticket catalog entry.") from None
        if len(entries) != len(items) or len({entry.id for entry in entries}) != len(entries):
            raise KixError("KIX returned an invalid ticket catalog page.")
        entries.sort(key=lambda entry: entry.id)
        return TicketCatalog(
            status="ok", entries=entries[:PAGE_SIZE], has_more=len(entries) > PAGE_SIZE
        )
