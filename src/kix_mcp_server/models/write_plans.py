"""Credential-free immutable proposal and durable single-use write state."""

from typing import Literal

from pydantic import Field, HttpUrl

from kix_mcp_server.models.creation import TicketCreatePayload
from kix_mcp_server.models.seed import SeedModel


class TicketProposal(SeedModel):
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    payload: TicketCreatePayload


class StoredTicketPlan(SeedModel):
    proposal: TicketProposal
    status: Literal["planned", "pending", "confirmed"] = "planned"
    ticket_id: int | None = Field(default=None, gt=0)


class PlanApproval(SeedModel):
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class TicketPreview(SeedModel):
    plan_id: str
    sha256: str
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    payload: TicketCreatePayload
    approval_required: bool = True
    state: Literal["planned", "pending", "confirmed"] = "planned"


class TicketCreationReceipt(SeedModel):
    plan_id: str
    ticket_id: int
    replayed: bool = False
