"""Bound targets of a ticket field change; five fixed fields, no free ticket patch."""

from typing import Literal

from pydantic import Field, model_validator

from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.states import StateDefinition

FIELDS = ("queue", "type", "priority", "owner", "responsible")
# Backend-documented agent notifications follow a queue, owner or responsible change.
NOTIFYING = frozenset({"queue", "owner", "responsible"})


class CatalogTarget(StrictModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=1024)
    valid_id: int = Field(gt=0)


class UserTarget(StrictModel):
    id: int = Field(gt=1)
    login: str = Field(min_length=1, max_length=1024)
    valid_id: int = Field(gt=0)
    is_agent: int = Field(ge=0, le=1)


def _omitted(value):
    return value is None


class FieldChanges(StrictModel):
    queue: CatalogTarget | None = Field(default=None, exclude_if=_omitted)
    type: CatalogTarget | None = Field(default=None, exclude_if=_omitted)
    priority: CatalogTarget | None = Field(default=None, exclude_if=_omitted)
    owner: UserTarget | None = Field(default=None, exclude_if=_omitted)
    responsible: UserTarget | None = Field(default=None, exclude_if=_omitted)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.ids():
            raise ValueError("A field plan needs at least one change")
        return self

    def ids(self) -> dict[str, int]:
        return {name: getattr(self, name).id for name in FIELDS if getattr(self, name) is not None}


def open_ticket_state(state: StateDefinition) -> bool:
    """Closed tickets would be unlocked by the backend; waiting ones can fail the update."""
    return state.valid_id == 1 and state.type_name.lower() in ("new", "open")


class FieldsReceipt(StrictModel):
    plan_id: str
    ticket_id: int = Field(gt=0)
    applied: dict[str, int]
    lock_id: int = Field(gt=0)
    lock_name: str
    replayed: bool = False
    verification: Literal["changed_and_bound_fields"] = "changed_and_bound_fields"
