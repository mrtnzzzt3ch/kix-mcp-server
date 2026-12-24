"""Credential-free immutable proposal and durable single-use write state."""

from typing import Literal

from pydantic import Field, HttpUrl

from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.creation import CreateArticle, TicketCreatePayload
from kix_mcp_server.models.local_binding import LocalPlanBinding
from kix_mcp_server.models.states import StateDefinition, StateReceipt
from kix_mcp_server.models.ticket_fields import FieldChanges, FieldsReceipt


class TicketProposal(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    payload: TicketCreatePayload


class NoteTarget(StrictModel):
    ticket_id: int = Field(gt=0)
    ticket_number: str = Field(max_length=256)
    title: str = Field(max_length=4096)
    queue_id: int = Field(gt=0)
    state_id: int = Field(gt=0)
    priority_id: int = Field(gt=0)
    type_id: int = Field(gt=0)
    changed_at: str | None = Field(default=None, max_length=128)


class NoteProposal(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation: Literal["add_note"]
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    target: NoteTarget
    payload: CreateArticle


class StateTarget(NoteTarget):
    state_name: str | None = Field(default=None, max_length=1024)
    changed_at: str = Field(min_length=1, max_length=128)
    owner_id: int = Field(gt=0)
    responsible_id: int = Field(gt=0)
    lock_id: int = Field(gt=0)
    lock_name: str = Field(min_length=1, max_length=1024)


class StateProposal(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation: Literal["set_state"]
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    target: StateTarget
    new_state: StateDefinition
    may_unlock: bool


class StatePreview(StateProposal):
    sha256: str
    approval_required: bool = True
    state: Literal["planned", "pending", "confirmed", "closed_not_written"] = "planned"


class FieldsTarget(StateTarget):
    """Display names as read with the ticket; untrusted and optional, IDs are binding."""

    queue_name: str | None = Field(default=None, max_length=1024)
    priority_name: str | None = Field(default=None, max_length=1024)
    type_name: str | None = Field(default=None, max_length=1024)
    owner_login: str | None = Field(default=None, max_length=1024)
    responsible_login: str | None = Field(default=None, max_length=1024)


class FieldsProposal(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation: Literal["set_fields"]
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    target: FieldsTarget
    current_state: StateDefinition
    changes: FieldChanges
    may_notify: bool


class FieldsPreview(FieldsProposal):
    sha256: str
    approval_required: bool = True
    state: Literal["planned", "pending", "confirmed", "closed_not_written"] = "planned"


class NoteResolution(StrictModel):
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    recorded_at: int = Field(gt=0)
    evidence: str = Field(min_length=20, max_length=4000)


class StoredTicketPlan(StrictModel):
    proposal: TicketProposal | NoteProposal | StateProposal | FieldsProposal
    status: Literal["planned", "pending", "confirmed", "closed_not_written"] = "planned"
    ticket_id: int | None = Field(default=None, gt=0)
    article_id: int | None = Field(default=None, gt=0)
    state_receipt: StateReceipt | None = None
    note_resolution: NoteResolution | None = Field(default=None, exclude_if=lambda v: v is None)
    fields_receipt: FieldsReceipt | None = Field(default=None, exclude_if=lambda v: v is None)


class PlanApproval(StrictModel):
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class TicketPreview(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    plan_id: str
    sha256: str
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    payload: TicketCreatePayload
    approval_required: bool = True
    state: Literal["planned", "pending", "confirmed", "closed_not_written"] = "planned"


class TicketCreationReceipt(StrictModel):
    plan_id: str
    ticket_id: int
    replayed: bool = False


class NotePreview(NoteProposal):
    sha256: str
    approval_required: bool = True
    state: Literal["planned", "pending", "confirmed", "closed_not_written"] = "planned"


class NoteReceipt(StrictModel):
    plan_id: str
    ticket_id: int
    article_id: int
    replayed: bool = False
