"""Small organisation pages and explicit, bounded contact membership resolution."""

from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from kix_mcp_server.models.contacts import (
    ContactPageRequest,
    OrganisationSummary,
    RelationshipStatus,
)


class OrganisationPage(BaseModel):
    organisations: list[OrganisationSummary]
    count: int
    limit: int
    offset: int


class OrganisationSearch(ContactPageRequest):
    query: str | None = Field(default=None, max_length=200)
    number: str | None = Field(default=None, max_length=256)

    @field_validator("query", "number")
    @classmethod
    def printable(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value or not value.isprintable():
            raise ValueError("Expected non-empty printable search text")
        return value

    @model_validator(mode="after")
    def condition(self) -> Self:
        if self.query is None and self.number is None:
            raise ValueError("At least one organisation condition is required")
        return self

    def to_search(self) -> dict:
        conditions = []
        if self.query is not None:
            conditions.append(dict(Field="Name", Operator="CONTAINS", Value=self.query))
        if self.number is not None:
            conditions.append(dict(Field="Number", Operator="EQ", Value=self.number))
        return {"Organisation": {"AND": conditions}}


class MembershipPageRequest(ContactPageRequest):
    limit: int = Field(default=10, ge=1, le=20)


class OrganisationResolution(BaseModel):
    organisation_id: int
    status: Literal["resolved", "unavailable"]
    organisation: OrganisationSummary | None = None


class ContactOrganisations(BaseModel):
    contact_id: int
    primary_organisation_id: int | None
    primary_status: RelationshipStatus = "unknown"
    primary_organisation: OrganisationSummary | None = None
    membership_ids: list[int] | None
    memberships_status: Literal["unknown", "listed"] = "unknown"
    other_organisations: list[OrganisationResolution] = Field(
        default_factory=list,
        description="Known primary excluded; with unknown primary, memberships may include it.",
    )
    count: int = 0
    limit: int
    offset: int
    has_more: bool | None = None
