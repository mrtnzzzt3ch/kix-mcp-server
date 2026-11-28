"""Validated, allowlisted ticket search; callers cannot submit raw API filters."""

import re
from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TicketSearch(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)

    query: str | None = Field(default=None, max_length=200)
    queue: str | None = Field(default=None, max_length=256)
    state: str | None = Field(default=None, max_length=256)
    queue_id: int | None = Field(default=None, gt=0)
    state_id: int | None = Field(default=None, gt=0)
    ticket_number: str | None = Field(default=None, max_length=256)
    owner_login: str | None = Field(default=None, max_length=256)
    responsible_login: str | None = Field(default=None, max_length=256)
    owner_id: int | None = Field(default=None, gt=0)
    responsible_id: int | None = Field(default=None, gt=0)
    contact_id: int | None = Field(default=None, gt=0)
    organisation_id: int | None = Field(default=None, gt=0)
    created_from: str | None = Field(default=None, max_length=19)
    created_before: str | None = Field(default=None, max_length=19)
    changed_from: str | None = Field(default=None, max_length=19)
    changed_before: str | None = Field(default=None, max_length=19)
    limit: int = Field(default=10, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @field_validator("query", "queue", "state", "ticket_number", "owner_login", "responsible_login")
    @classmethod
    def validate_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value or not value.isprintable():
            raise ValueError("Search text must be non-empty printable text")
        return value

    @field_validator("created_from", "created_before", "changed_from", "changed_before")
    @classmethod
    def validate_time(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}", value):
            raise ValueError("Use YYYY-MM-DD HH:MM:SS in KIX server time, without timezone")
        datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        return value

    @model_validator(mode="after")
    def validate_conditions(self) -> Self:
        if all(
            value is None
            for value in (
                self.query,
                self.queue,
                self.state,
                self.queue_id,
                self.state_id,
                self.ticket_number,
                self.owner_login,
                self.owner_id,
                self.responsible_login,
                self.responsible_id,
                self.contact_id,
                self.organisation_id,
                self.created_from,
                self.created_before,
                self.changed_from,
                self.changed_before,
            )
        ):
            raise ValueError("At least one search condition is required")
        if self.queue is not None and self.queue_id is not None:
            raise ValueError("Choose queue name or queue ID, not both")
        if self.state is not None and self.state_id is not None:
            raise ValueError("Choose state name or state ID, not both")
        if self.owner_login is not None and self.owner_id is not None:
            raise ValueError("Choose owner login or ID, not both")
        if self.responsible_login is not None and self.responsible_id is not None:
            raise ValueError("Choose responsible login or ID, not both")
        for start, end in (
            (self.created_from, self.created_before),
            (self.changed_from, self.changed_before),
        ):
            if start is not None and end is not None and start >= end:
                raise ValueError("The inclusive start must be earlier than the exclusive end")
        return self

    def to_search(self) -> dict[str, object]:
        conditions: dict[str, object] = {}
        and_conditions = [
            {"Field": field, "Operator": "EQ", "Value": value}
            for field, value in (
                ("Queue", self.queue),
                ("State", self.state),
                ("QueueID", self.queue_id),
                ("StateID", self.state_id),
                ("TicketNumber", self.ticket_number),
                ("Owner", self.owner_login),
                ("OwnerID", self.owner_id),
                ("Responsible", self.responsible_login),
                ("ResponsibleID", self.responsible_id),
            )
            if value is not None
        ]
        and_conditions.extend(
            {"Field": field, "Operator": "EQ", "Value": value, "Type": "NUMERIC"}
            for field, value in (
                ("ContactID", self.contact_id),
                ("OrganisationID", self.organisation_id),
            )
            if value is not None
        )
        and_conditions.extend(
            {"Field": field, "Operator": operator, "Value": value, "Type": "DATETIME"}
            for field, operator, value in (
                ("CreateTime", "GTE", self.created_from),
                ("CreateTime", "LT", self.created_before),
                ("LastChangeTime", "GTE", self.changed_from),
                ("LastChangeTime", "LT", self.changed_before),
            )
            if value is not None
        )
        if and_conditions:
            conditions["AND"] = and_conditions
        if self.query is not None:
            conditions["OR"] = [
                {"Field": field, "Operator": "CONTAINS", "Value": self.query}
                for field in ("Title", "TicketNumber")
            ]
        return {"Ticket": conditions}
