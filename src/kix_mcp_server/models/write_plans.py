"""Credential-free immutable proposal and durable single-use write state."""

from typing import Literal

from pydantic import Field, HttpUrl

from kix_mcp_server.models.creation import CreateArticle, TicketCreatePayload
from kix_mcp_server.models.seed import SeedModel


class TicketProposal(SeedModel):
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    payload: TicketCreatePayload


class NoteTarget(SeedModel):
    ticket_id: int = Field(gt=0)
    ticket_number: str = Field(max_length=256)
    title: str = Field(max_length=4096)
    queue_id: int = Field(gt=0)
    state_id: int = Field(gt=0)
    priority_id: int = Field(gt=0)
    type_id: int = Field(gt=0)
    changed_at: str | None = Field(default=None, max_length=128)


class NoteProposal(SeedModel):
    operation: Literal["add_note"]
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    target: NoteTarget
    payload: CreateArticle


class StoredTicketPlan(SeedModel):
    proposal: TicketProposal | NoteProposal
    status: Literal["planned", "pending", "confirmed"] = "planned"
    ticket_id: int | None = Field(default=None, gt=0)
    article_id: int | None = Field(default=None, gt=0)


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


class NotePreview(NoteProposal):
    sha256: str
    approval_required: bool = True
    state: Literal["planned", "pending", "confirmed"] = "planned"


class NoteReceipt(SeedModel):
    plan_id: str
    ticket_id: int
    article_id: int
    replayed: bool = False
