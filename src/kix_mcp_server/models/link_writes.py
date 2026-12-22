"""Immutable private Link plans; technical direction is bound, never reinterpreted."""

from typing import Literal

from pydantic import Field, model_validator

from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.local_binding import LocalPlanBinding

WritableObject = Literal["Ticket", "ConfigItem"]
PlanState = Literal["planned", "pending", "confirmed"]


class LinkEnd(StrictModel):
    object_type: WritableObject
    object_id: int = Field(gt=0)
    number: str | None = Field(default=None, max_length=256)
    name: str | None = Field(default=None, max_length=4096)


class LinkProposal(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation: Literal["create_link", "remove_link"]
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: str = Field(min_length=1, max_length=2048)
    writer_login: str = Field(min_length=1, max_length=256)
    expires_at: int = Field(gt=0)
    source: LinkEnd
    target: LinkEnd
    link_type: str = Field(min_length=1, max_length=256)
    link_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def bound(self):
        if (self.operation == "remove_link") != (self.link_id is not None):
            raise ValueError("Only removal plans bind an existing link ID")
        if (self.source.object_type, self.source.object_id) == (
            self.target.object_type,
            self.target.object_id,
        ):
            raise ValueError("Self links are not permitted")
        if self.source.object_type == self.target.object_type == "Ticket":
            raise ValueError("Ticket-Ticket links are outside F1")
        return self


class LinkReceipt(StrictModel):
    operation: Literal["create_link", "remove_link"]
    plan_id: str
    link_id: int = Field(gt=0)
    replayed: bool = False


class ExistingLink(StrictModel):
    """One link that an end of a new link already has; information only, not part of the digest."""

    end: Literal["source", "target"]
    link_id: int = Field(gt=0)
    link_type: str = Field(min_length=1, max_length=256)
    direction: Literal["incoming", "outgoing"]
    peer_object: WritableObject
    peer_id: int = Field(gt=0)
    peer_number: str | None = Field(default=None, max_length=256)
    peer_name: str | None = Field(default=None, max_length=4096)


class StoredLinkPlan(StrictModel):
    proposal: LinkProposal
    existing: list[ExistingLink] = Field(default_factory=list)
    existing_complete: bool | None = None
    status: PlanState = "planned"
    link_id: int | None = Field(default=None, gt=0)
    receipt: LinkReceipt | None = None


class LinkPreview(LinkProposal):
    sha256: str
    existing: list[ExistingLink] = Field(default_factory=list)
    existing_complete: bool | None = None
    approval_required: bool = True
    state: PlanState = "planned"
