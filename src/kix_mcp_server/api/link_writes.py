"""Documented Link routes only: GET/POST /links, GET/DELETE /links/{LinkID}.

Never search by Type and never call /links/types (backend TypeLookup by name may INSERT).
The backend itself rejects unsupported type/object pairs, self links and duplicates.
"""

import json

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.links import LINK_FIELDS, LinkClient
from kix_mcp_server.models.link_writes import LinkEnd
from kix_mcp_server.models.links import RawLink

SCAN_LIMIT = 200


class ScanLink(RawLink):
    """Neighbour links may involve any object kind; only their identity is compared."""

    source_object: str = Field(validation_alias="SourceObject", min_length=1, max_length=256)
    target_object: str = Field(validation_alias="TargetObject", min_length=1, max_length=256)


class TooManyLinks(KixError):
    pass


class _Created(BaseModel):
    model_config = ConfigDict(strict=False, extra="ignore", hide_input_in_errors=True)
    LinkID: int = Field(gt=0)


def link_id(value: object) -> int:
    if type(value) is int and value > 0:
        return value
    raise KixError("Expected a positive integer link ID.")


class LinkWriteClient(LinkClient):
    async def read_end(self, kind: str, object_id: int) -> LinkEnd:
        if type(object_id) is not int or object_id < 1:
            raise KixError("Expected a positive integer object ID.")
        end = await self._read_object(kind, object_id)
        return LinkEnd(**end.model_dump())

    async def scan_links(self, kind: str, object_id: int) -> list[ScanLink]:
        search = {
            "Link": {
                "AND": [
                    dict(Field="Object", Operator="EQ", Value=kind),
                    dict(Field="ObjectID", Operator="EQ", Value=str(object_id)),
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
                "limit": SCAN_LIMIT + 1,
                "sort": "Link.ID:numeric",
                "search": json.dumps(search, separators=(",", ":")),
            },
        )
        try:
            raw = data.get("Link", [])
            if not isinstance(raw, list):
                raise ValueError("Invalid link list")
            links = [ScanLink.model_validate(row) for row in raw]
        except (ValidationError, ValueError):
            raise KixError("KIX returned an invalid link list.") from None
        if len(links) > SCAN_LIMIT:
            raise TooManyLinks("Too many existing links to verify duplicates safely.")
        for link in links:
            if (link.source_object, link.source_id) != (kind, object_id) and (
                link.target_object,
                link.target_id,
            ) != (kind, object_id):
                raise KixError("KIX returned a link not bound to the scanned object.")
        return links

    async def read_peer(self, kind: str, object_id: int) -> tuple[str | None, str | None]:
        """Number and name of a neighbour; both unknown if this account may not read it."""
        try:
            peer = await self._read_object(kind, object_id)
        except KixHTTPError as error:
            if error.status_code not in (403, 404):
                raise
            return None, None
        return peer.number, peer.name

    async def get_link(self, value: int) -> RawLink:
        data = await request_json(
            self._http,
            "GET",
            f"links/{link_id(value)}",
            headers=self._headers(),
            params={"fields": LINK_FIELDS},
        )
        try:
            link = RawLink.model_validate(data["Link"])
        except (KeyError, ValidationError):
            raise KixError("Link is invalid or not a writable Ticket/ConfigItem pair.") from None
        if link.link_id != value:
            raise KixError("KIX returned a different link.")
        return link

    async def create_link(self, source: LinkEnd, target: LinkEnd, link_type: str) -> int:
        body = {
            "Link": {
                "SourceObject": source.object_type,
                "SourceKey": str(source.object_id),
                "TargetObject": target.object_type,
                "TargetKey": str(target.object_id),
                "Type": link_type,
            }
        }
        data = await request_json(
            self._http, "POST", "links", headers=self._headers(), json=body, expected=201
        )
        try:
            return _Created.model_validate(data).LinkID
        except ValidationError:
            raise KixError("KIX did not return a valid link ID; outcome uncertain.") from None

    async def delete_link(self, value: int) -> None:
        await request_json(
            self._http,
            "DELETE",
            f"links/{link_id(value)}",
            headers=self._headers(),
            expected=(200, 204),
        )
