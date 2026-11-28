"""Minimal contact projections and separately resolved ticket relationships."""

import re
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PositiveID = Annotated[int, Field(strict=True, gt=0)]


class ContactSummary(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    contact_id: PositiveID = Field(validation_alias="ID")
    fullname: str | None = Field(default=None, validation_alias="Fullname", max_length=1024)
    primary_organisation_id: int | None = Field(
        default=None, validation_alias="PrimaryOrganisationID", ge=0
    )
    organisation_ids: list[PositiveID] | None = Field(
        default=None, validation_alias="OrganisationIDs", max_length=100
    )
    valid_id: int | None = Field(default=None, validation_alias="ValidID", ge=0)
    email: str | None = Field(default=None, validation_alias="Email", max_length=1024)
    email_included: bool = False


class OrganisationSummary(BaseModel):
    model_config = ContactSummary.model_config
    organisation_id: PositiveID = Field(validation_alias="ID")
    name: str | None = Field(default=None, validation_alias="Name", max_length=1024)
    number: str | None = Field(default=None, validation_alias="Number", max_length=256)


class ContactPage(BaseModel):
    contacts: list[ContactSummary]
    count: int
    limit: int
    offset: int


class ContactPageRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    limit: int = Field(default=10, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class ContactSearch(ContactPageRequest):
    query: str | None = Field(default=None, max_length=200)
    organisation_id: int | None = Field(default=None, gt=0)

    @field_validator("query")
    @classmethod
    def printable(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value or not value.isprintable():
            raise ValueError("Expected non-empty printable name search")
        return value

    @model_validator(mode="after")
    def condition(self) -> Self:
        if self.query is None and self.organisation_id is None:
            raise ValueError("At least one contact condition is required")
        return self

    def to_search(self) -> dict:
        search = {}
        if self.query is not None:
            search["OR"] = [
                dict(Field=field, Operator="CONTAINS", Value=self.query)
                for field in ("Firstname", "Lastname")
            ]
        if self.organisation_id is not None:
            search["AND"] = [
                dict(
                    Field="OrganisationID",
                    Operator="EQ",
                    Type="NUMERIC",
                    Value=self.organisation_id,
                )
            ]
        return {"Contact": search}


class TicketContactBindings(BaseModel):
    model_config = ContactSummary.model_config
    ticket_id: PositiveID = Field(validation_alias="TicketID")
    contact_id: int | None = Field(default=None, validation_alias="ContactID", ge=0)
    organisation_id: int | None = Field(default=None, validation_alias="OrganisationID", ge=0)

    @field_validator("contact_id", "organisation_id", mode="before")
    @classmethod
    def canonical_id(cls, value):
        # The official Ticket schema uses strings for these two numeric relationships.
        if isinstance(value, str) and re.fullmatch(r"0|[1-9][0-9]{0,18}", value):
            return int(value)
        return value


RelationshipStatus = Literal["unknown", "not_assigned", "resolved", "unavailable"]


class TicketContactContext(BaseModel):
    ticket_id: int
    contact_id: int | None
    organisation_id: int | None
    contact: ContactSummary | None = None
    organisation: OrganisationSummary | None = None
    contact_status: RelationshipStatus = "unknown"
    organisation_status: RelationshipStatus = "unknown"
