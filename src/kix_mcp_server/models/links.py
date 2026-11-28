"""Bounded link records; technical orientation is not an inferred dependency meaning."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from kix_mcp_server.models.contacts import ContactPageRequest

ObjectType = Literal["Ticket", "ConfigItem"]


class LinkPageRequest(ContactPageRequest):
    limit: int = Field(default=10, ge=1, le=20)


class RawLink(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    link_id: int = Field(validation_alias="ID", gt=0)
    source_object: ObjectType = Field(validation_alias="SourceObject")
    source_id: int = Field(validation_alias="SourceKey", gt=0)
    target_object: ObjectType = Field(validation_alias="TargetObject")
    target_id: int = Field(validation_alias="TargetKey", gt=0)
    link_type: str = Field(validation_alias="Type", min_length=1, max_length=256)

    @field_validator("source_id", "target_id", mode="before")
    @classmethod
    def canonical_id(cls, value):
        if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,18}", value):
            return int(value)
        return value


class LinkedObject(BaseModel):
    model_config = RawLink.model_config
    object_type: ObjectType
    object_id: int = Field(gt=0)
    number: str | None = Field(default=None, max_length=256)
    name: str | None = Field(default=None, max_length=4096)


class ResolvedLink(BaseModel):
    link_id: int
    link_type: str
    direction: Literal["incoming", "outgoing"]
    peer_object: ObjectType
    peer_id: int
    status: Literal["resolved", "unavailable"]
    peer: LinkedObject | None = None


class LinkPage(BaseModel):
    source: LinkedObject
    links: list[ResolvedLink]
    count: int
    limit: int
    offset: int
