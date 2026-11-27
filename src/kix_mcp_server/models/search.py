"""Validated, allowlisted ticket search; callers cannot submit raw API filters."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TicketSearch(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)

    query: str | None = Field(default=None, max_length=200)
    queue: str | None = Field(default=None, max_length=256)
    state: str | None = Field(default=None, max_length=256)
    queue_id: int | None = Field(default=None, gt=0)
    state_id: int | None = Field(default=None, gt=0)
    limit: int = Field(default=10, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @field_validator("query", "queue", "state")
    @classmethod
    def validate_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value or not value.isprintable():
            raise ValueError("Search text must be non-empty printable text")
        return value

    @model_validator(mode="after")
    def validate_conditions(self) -> Self:
        if all(
            value is None
            for value in (self.query, self.queue, self.state, self.queue_id, self.state_id)
        ):
            raise ValueError("At least one search condition is required")
        if self.queue is not None and self.queue_id is not None:
            raise ValueError("Choose queue name or queue ID, not both")
        if self.state is not None and self.state_id is not None:
            raise ValueError("Choose state name or state ID, not both")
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
            )
            if value is not None
        ]
        if and_conditions:
            conditions["AND"] = and_conditions
        if self.query is not None:
            conditions["OR"] = [
                {"Field": field, "Operator": "CONTAINS", "Value": self.query}
                for field in ("Title", "TicketNumber")
            ]
        return {"Ticket": conditions}
