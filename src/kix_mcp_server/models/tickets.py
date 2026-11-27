"""Small ticket projection with backend-supplied display names."""

from pydantic import BaseModel, ConfigDict, Field


class TicketSummary(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, hide_input_in_errors=True)

    ticket_id: int = Field(validation_alias="TicketID", gt=0)
    ticket_number: str = Field(validation_alias="TicketNumber", max_length=256)
    title: str = Field(validation_alias="Title", max_length=4096)
    queue_id: int = Field(validation_alias="QueueID", gt=0)
    state_id: int = Field(validation_alias="StateID", gt=0)
    priority_id: int = Field(validation_alias="PriorityID", gt=0)
    queue_name: str | None = Field(default=None, validation_alias="Queue", max_length=1024)
    state_name: str | None = Field(default=None, validation_alias="State", max_length=1024)
    priority_name: str | None = Field(default=None, validation_alias="Priority", max_length=1024)


class TicketCollection(BaseModel):
    tickets: list[TicketSummary] = Field(validation_alias="Ticket", max_length=100)


class TicketEnvelope(BaseModel):
    ticket: TicketSummary = Field(validation_alias="Ticket")


class TicketPage(BaseModel):
    tickets: list[TicketSummary]
    count: int
    limit: int
    offset: int
