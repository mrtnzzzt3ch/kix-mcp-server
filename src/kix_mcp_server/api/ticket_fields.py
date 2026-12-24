"""Fixed single-object reads for field targets and a five-field PATCH contract."""

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.state import TicketStateClient, positive_id
from kix_mcp_server.models.ticket_fields import FIELDS, CatalogTarget, UserTarget

# field: (route, envelope, ID field, name field)
CATALOGS = {
    "queue": ("system/ticket/queues", "Queue", "QueueID", "Fullname"),
    "type": ("system/ticket/types", "TicketType", "ID", "Name"),
    "priority": ("system/ticket/priorities", "Priority", "ID", "Name"),
}
USERS = "system/users"
PATCH_KEYS = {
    "queue": "QueueID",
    "type": "TypeID",
    "priority": "PriorityID",
    "owner": "OwnerID",
    "responsible": "ResponsibleID",
}


def _flag(value: object) -> int:
    if type(value) is int and value in (0, 1):
        return value
    if value in ("0", "1"):
        return int(value)
    raise KixError("KIX returned invalid ticket field metadata.")


class TicketFieldsClient(TicketStateClient):
    async def _target(self, route: str, envelope: str, names: tuple[str, ...], target_id: int):
        try:
            raw = await request_json(
                self._http,
                "GET",
                f"{route}/{target_id}",
                headers=self._headers(),
                params={"fields": ",".join(f"{envelope}.{name}" for name in names)},
            )
        except KixHTTPError as error:
            if error.status_code not in (403, 404):
                raise
            # Names the exact read the writer account lacks; no object data is disclosed.
            raise KixError(
                f"Target is not readable for the writer account (HTTP {error.status_code}, "
                f"GET /{route}/{{id}}); no change proposed or sent."
            ) from None
        item = raw.get(envelope)
        if not isinstance(item, dict) or positive_id(item.get(names[0])) != target_id:
            raise KixError("KIX returned invalid or different ticket field metadata.")
        return item

    async def get_catalog_target(self, field: str, target_id: int) -> CatalogTarget:
        route, envelope, id_field, name_field = CATALOGS[field]
        item = await self._target(route, envelope, (id_field, name_field, "ValidID"), target_id)
        try:
            return CatalogTarget(
                id=target_id, name=item.get(name_field), valid_id=positive_id(item.get("ValidID"))
            )
        except ValidationError:
            raise KixError("KIX returned invalid ticket field metadata.") from None

    async def get_user_target(self, user_id: int) -> UserTarget:
        item = await self._target(
            USERS, "User", ("UserID", "UserLogin", "ValidID", "IsAgent"), user_id
        )
        try:
            return UserTarget(
                id=user_id,
                login=item.get("UserLogin"),
                valid_id=positive_id(item.get("ValidID")),
                is_agent=_flag(item.get("IsAgent")),
            )
        except ValidationError:
            raise KixError("KIX returned invalid ticket field metadata.") from None

    async def patch_fields(self, ticket_id: int, values: dict[str, int]) -> None:
        if (
            not values
            or not set(values) <= set(FIELDS)
            or any(type(value) is not int or value < 1 for value in (ticket_id, *values.values()))
        ):
            raise KixError("Expected one to five positive ticket field IDs.")
        raw = await request_json(
            self._http,
            "PATCH",
            f"tickets/{ticket_id}",
            headers=self._headers(),
            json={"Ticket": {PATCH_KEYS[name]: values[name] for name in FIELDS if name in values}},
        )
        if positive_id(raw.get("TicketID")) != ticket_id:
            raise KixError("KIX field result refers to a different ticket; outcome uncertain.")
