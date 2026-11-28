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


class TicketDetails(TicketSummary):
    """Optional backend fields: absence is unknown, never an inferred value."""

    owner_id: int | None = Field(default=None, validation_alias="OwnerID", ge=0)
    owner_login: str | None = Field(default=None, validation_alias="Owner", max_length=1024)
    responsible_id: int | None = Field(default=None, validation_alias="ResponsibleID", ge=0)
    responsible_login: str | None = Field(
        default=None, validation_alias="Responsible", max_length=1024
    )
    type_id: int | None = Field(default=None, validation_alias="TypeID", ge=0)
    type_name: str | None = Field(default=None, validation_alias="Type", max_length=1024)
    lock_id: int | None = Field(default=None, validation_alias="LockID", ge=0)
    lock_name: str | None = Field(default=None, validation_alias="Lock", max_length=1024)
    created_at: str | None = Field(default=None, validation_alias="Created", max_length=128)
    changed_at: str | None = Field(default=None, validation_alias="Changed", max_length=128)


class TicketCollection(BaseModel):
    tickets: list[TicketSummary] = Field(validation_alias="Ticket", max_length=100)


class TicketEnvelope(BaseModel):
    ticket: TicketDetails = Field(validation_alias="Ticket")


class TicketPage(BaseModel):
    tickets: list[TicketSummary]
    count: int
    limit: int
    offset: int
