"""Shared internal-note creation payload: no owner, recipients or attachments."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CreateArticle(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)

    subject: str = Field(serialization_alias="Subject", max_length=128)
    body: str = Field(serialization_alias="Body", max_length=2000)
    content_type: Literal["text/plain; charset=utf-8"] = Field(serialization_alias="ContentType")
    channel_id: int = Field(serialization_alias="ChannelID", gt=0)
    sender_type_id: int = Field(serialization_alias="SenderTypeID", gt=0)
    customer_visible: int = Field(serialization_alias="CustomerVisible", ge=0, le=0)
    do_not_send_email: int = Field(serialization_alias="DoNotSendEmail", ge=1, le=1)
    no_agent_notify: int = Field(serialization_alias="NoAgentNotify", ge=1, le=1)


class TicketCreatePayload(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)

    title: str = Field(serialization_alias="Title", max_length=128)
    queue_id: int = Field(serialization_alias="QueueID", gt=0)
    state_id: int = Field(serialization_alias="StateID", gt=0)
    priority_id: int = Field(serialization_alias="PriorityID", gt=0)
    type_id: int = Field(serialization_alias="TypeID", gt=0)
    articles: tuple[CreateArticle, ...] = Field(
        serialization_alias="Articles", min_length=1, max_length=1
    )
