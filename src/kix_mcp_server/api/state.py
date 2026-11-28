"""Fixed status metadata reads and a StateID-only PATCH contract."""

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from kix_mcp_server.api.client import KixClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.states import StateDefinition


class _State(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)
    ID: int = Field(gt=0)
    Name: str = Field(min_length=1, max_length=1024)
    TypeID: int = Field(gt=0)
    ValidID: int = Field(gt=0)


class _Type(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)
    # The official single StateTypeGet currently returns the route ID as a string.
    ID: int | str
    Name: str = Field(min_length=1, max_length=256)


def positive_id(value: object) -> int:
    if type(value) is int and value > 0:
        return value
    if type(value) is str and value.isascii() and value.isdigit() and 0 < len(value) <= 20:
        number = int(value)
        if number > 0 and str(number) == value:
            return number
    raise KixError("KIX returned an invalid status operation ID.")


class TicketStateClient(KixClient):
    async def get_state(self, state_id: int) -> StateDefinition:
        if type(state_id) is not int or state_id < 1:
            raise KixError("Expected a positive integer state ID.")
        raw = await request_json(
            self._http,
            "GET",
            f"system/ticket/states/{state_id}",
            headers=self._headers(),
            params={
                "fields": "TicketState.ID,TicketState.Name,TicketState.TypeID,TicketState.ValidID"
            },
        )
        try:
            state = _State.model_validate(raw.get("TicketState"))
            if state.ID != state_id:
                raise KixError("KIX returned a different state.")
            raw_type = await request_json(
                self._http,
                "GET",
                f"system/ticket/states/types/{state.TypeID}",
                headers=self._headers(),
                params={"fields": "StateType.ID,StateType.Name"},
            )
            kind = _Type.model_validate(raw_type.get("StateType"))
            if positive_id(kind.ID) != state.TypeID:
                raise KixError("KIX returned a different state type.")
            return StateDefinition(
                state_id=state.ID,
                name=state.Name,
                type_id=state.TypeID,
                type_name=kind.Name,
                valid_id=state.ValidID,
            )
        except ValidationError:
            raise KixError("KIX returned invalid state metadata.") from None

    async def set_ticket_state(self, ticket_id: int, state_id: int) -> None:
        if any(type(value) is not int or value < 1 for value in (ticket_id, state_id)):
            raise KixError("Expected positive integer ticket and state IDs.")
        raw = await request_json(
            self._http,
            "PATCH",
            f"tickets/{ticket_id}",
            headers=self._headers(),
            json={"Ticket": {"StateID": state_id}},
        )
        if positive_id(raw.get("TicketID")) != ticket_id:
            raise KixError("KIX state result refers to a different ticket; outcome uncertain.")
