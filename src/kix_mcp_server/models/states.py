"""Bound status-only plans; no arbitrary ticket patch payload."""

from typing import Literal

from pydantic import Field

from kix_mcp_server.models.base import StrictModel


class StateDefinition(StrictModel):
    state_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=1024)
    type_id: int = Field(gt=0)
    type_name: str = Field(min_length=1, max_length=256)
    valid_id: int = Field(gt=0)


class StateReceipt(StrictModel):
    plan_id: str
    ticket_id: int = Field(gt=0)
    previous_state_id: int = Field(gt=0)
    state_id: int = Field(gt=0)
    lock_id: int = Field(gt=0)
    lock_name: str
    replayed: bool = False
    verification: Literal["state_and_bound_fields"] = "state_and_bound_fields"
