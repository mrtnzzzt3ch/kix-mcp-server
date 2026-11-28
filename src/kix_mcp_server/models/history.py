"""History records are recorded snapshots, never inferred before/after transitions."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from kix_mcp_server.models.articles import ArticleText


class HistoryRecord(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)

    history_id: int = Field(validation_alias="HistoryID", gt=0)
    ticket_id: int = Field(validation_alias="TicketID", gt=0)
    article_id: int = Field(validation_alias="ArticleID", ge=0)
    actor_id: int = Field(validation_alias="CreateBy", ge=0)
    created_at: str = Field(validation_alias="CreateTime", max_length=128)
    history_type: str = Field(validation_alias="HistoryType", max_length=256)
    history_type_id: int = Field(validation_alias="HistoryTypeID", ge=0)
    description: str = Field(validation_alias="Name", max_length=8192)
    owner_id: int = Field(validation_alias="OwnerID", ge=0)
    priority_id: int = Field(validation_alias="PriorityID", ge=0)
    queue_id: int = Field(validation_alias="QueueID", ge=0)
    state_id: int = Field(validation_alias="StateID", ge=0)
    type_id: int = Field(validation_alias="TypeID", ge=0)

    @field_validator("created_at")
    @classmethod
    def valid_time(cls, value: str) -> str:
        datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        return value


class HistoryCollection(BaseModel):
    entries: list[HistoryRecord] = Field(validation_alias="History", max_length=100)


class HistoryEntry(BaseModel):
    history_id: int
    ticket_id: int
    article_id: int
    actor_id: int
    actor_login: str | None
    created_at: str
    history_type: str
    description: str
    description_truncated: bool
    owner_id: int
    priority_id: int
    queue_id: int
    state_id: int


class HistoryPage(BaseModel):
    ticket_id: int
    entries: list[HistoryEntry]
    count: int
    limit: int
    offset: int
    has_more: bool
    next_offset: int | None
    actor_names_complete: bool


class SourceProgress(BaseModel):
    count: int
    offset: int
    has_more: bool
    next_offset: int


class TimelineEntry(BaseModel):
    kind: Literal["article", "history"]
    created_at: str
    article: ArticleText | None = None
    history: HistoryEntry | None = None


class TicketTimeline(BaseModel):
    ticket_id: int
    entries: list[TimelineEntry]
    history: SourceProgress
    articles: SourceProgress
    pagination_complete: bool
    content_complete: bool
    actor_names_complete: bool
    starts_at_beginning: bool
    snapshot_guaranteed: bool = False
    time_basis: str = "KIX server time; timezone unknown"
    ordering_scope: str = (
        "Returned entries only; source offsets are independent, not a global cursor."
    )
