"""Minimal ticket catalog projections; names remain untrusted data."""

from typing import Literal

from pydantic import BaseModel, Field


class TicketCatalogEntry(BaseModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=1024)
    valid_id: int | None = Field(default=None, ge=0)


class TicketCatalog(BaseModel):
    status: Literal["ok", "unavailable"]
    entries: list[TicketCatalogEntry]
    has_more: bool
    missing_right: str | None = None


class TicketCatalogs(BaseModel):
    queues: TicketCatalog
    states: TicketCatalog
    priorities: TicketCatalog
    types: TicketCatalog
    offset: int
