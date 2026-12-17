"""Fixed source-bound Link search, API filter before paging, and separate peer reads.

Never search by Type or call /links/types: the backend TypeLookup by name may INSERT.
"""

import json

from pydantic import ValidationError

from kix_mcp_server.api.contacts import positive_id
from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.models.links import (
    LinkedObject,
    LinkPage,
    LinkPageRequest,
    RawLink,
    ResolvedLink,
)

LINK_FIELDS = ",".join(
    "Link." + key
    for key in ("ID", "SourceObject", "SourceKey", "TargetObject", "TargetKey", "Type")
)
OBJECTS = {
    "Ticket": ("tickets", "TicketID", "TicketNumber", "Title"),
    "ConfigItem": ("cmdb/configitems", "ConfigItemID", "Number", "Name"),
}


class LinkClient(SessionClient):
    async def list_ticket_asset_links(self, ticket_id: int, *, limit=10, offset=0) -> LinkPage:
        return await self._list_links("Ticket", ticket_id, limit=limit, offset=offset)

    async def list_asset_ticket_links(self, asset_id: int, *, limit=10, offset=0) -> LinkPage:
        return await self._list_links("ConfigItem", asset_id, limit=limit, offset=offset)

    async def list_asset_asset_links(self, asset_id: int, *, limit=10, offset=0) -> LinkPage:
        return await self._list_links(
            "ConfigItem", asset_id, limit=limit, offset=offset, peer_kind="ConfigItem"
        )

    async def _read_object(self, kind, object_id) -> LinkedObject:
        route, idkey, numberkey, namekey = OBJECTS[kind]
        data = await request_json(
            self._http,
            "GET",
            f"{route}/{object_id}",
            headers=self._headers(),
            params={"fields": ",".join(kind + "." + k for k in (idkey, numberkey, namekey))},
        )
        try:
            raw = data[kind]
            if not isinstance(raw, dict):
                raise ValueError("Expected object")
            result = LinkedObject(
                object_type=kind,
                object_id=raw[idkey],
                number=raw.get(numberkey),
                name=raw.get(namekey),
            )
            if result.object_id != object_id:
                raise ValueError("Object binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or mismatched linked object.") from None
        return result

    async def _list_links(self, kind, object_id, *, limit, offset, peer_kind=None) -> LinkPage:
        positive_id(object_id)
        try:
            page = LinkPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError("Expected link limit 1..20 and non-negative integer offset.") from None
        source = await self._read_object(kind, object_id)
        if peer_kind is None:
            peer_kind = "ConfigItem" if kind == "Ticket" else "Ticket"
        search = {
            "Link": {
                "AND": [
                    dict(Field="Object", Operator="EQ", Value=kind),
                    dict(Field="ObjectID", Operator="EQ", Value=str(object_id)),
                ]
            }
        }
        same_kind = peer_kind == kind
        filter_by = {
            "Link": {
                "AND" if same_kind else "OR": [
                    dict(Field=field, Operator="EQ", Value=peer_kind)
                    for field in ("SourceObject", "TargetObject")
                ]
            }
        }
        data = await request_json(
            self._http,
            "GET",
            "links",
            headers=self._headers(),
            params={
                "fields": LINK_FIELDS,
                "limit": page.limit,
                "offset": page.offset,
                "sort": "Link.ID:numeric",
                "search": json.dumps(search, separators=(",", ":")),
                "filter": json.dumps(filter_by, separators=(",", ":")),
            },
        )
        try:
            raw = data["Link"]
            if not isinstance(raw, list) or len(raw) > page.limit:
                raise ValueError("Invalid page")
            links = [RawLink.model_validate(row) for row in raw]
            ids = [link.link_id for link in links]
            if ids != sorted(set(ids)):
                raise ValueError("Invalid link order")
            checked = []
            for link in links:
                if {link.source_object, link.target_object} != {kind, peer_kind}:
                    raise ValueError("Unexpected link pair")
                if (link.source_object, link.source_id) == (link.target_object, link.target_id):
                    raise ValueError("Self link")
                if (link.source_object, link.source_id) == (kind, object_id):
                    direction, peer_id = "outgoing", link.target_id
                elif (link.target_object, link.target_id) == (kind, object_id):
                    direction, peer_id = "incoming", link.source_id
                else:
                    raise ValueError("Link is not bound to source")
                checked.append((link, direction, peer_id))
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or unbound link page.") from None
        cache = {}
        result = []
        for link, direction, peer_id in checked:
            if peer_id not in cache:
                try:
                    peer = await self._read_object(peer_kind, peer_id)
                except KixError as error:
                    if not isinstance(error, KixHTTPError) or error.status_code not in (403, 404):
                        raise
                    cache[peer_id] = ("unavailable", None)
                else:
                    cache[peer_id] = ("resolved", peer)
            status, peer = cache[peer_id]
            result.append(
                ResolvedLink(
                    link_id=link.link_id,
                    link_type=link.link_type,
                    direction=direction,
                    peer_object=peer_kind,
                    peer_id=peer_id,
                    status=status,
                    peer=peer,
                )
            )
        return LinkPage(
            source=source, links=result, count=len(result), limit=page.limit, offset=page.offset
        )
