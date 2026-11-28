"""Strict synthetic-only plans, independent of credentials and network access."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.creation import CreateArticle as SeedArticle
from kix_mcp_server.models.creation import TicketCreatePayload as SeedTicket

__all__ = ["SeedArticle", "SeedTicket", "SeedModel", "SeedItem", "SeedPlan", "SeedResult"]


class SeedModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)


class SeedItem(SeedModel):
    ordinal: int = Field(ge=1, le=20)
    expected_title: str = Field(max_length=128)
    ticket: SeedTicket


class SeedPlan(SeedModel):
    version: Literal[1] = 1
    run_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")
    target_url: HttpUrl
    writer_login: str = Field(min_length=1, max_length=256)
    items: tuple[SeedItem, ...] = Field(min_length=1, max_length=20)

    @field_validator("target_url")
    @classmethod
    def valid_url(cls, value: HttpUrl) -> HttpUrl:
        return KixSettings.validate_base_url(value)

    @field_validator("writer_login")
    @classmethod
    def valid_login(cls, value: str) -> str:
        return KixSettings.validate_username(value)

    @model_validator(mode="after")
    def synthetic_only(self) -> Self:
        first = self.items[0].ticket
        for ordinal, item in enumerate(self.items, 1):
            title = f"[MCP-SEED:{self.run_id}:{ordinal:04d}] Synthetic ticket"
            article = item.ticket.articles[0]
            if (
                item.ordinal != ordinal
                or item.expected_title != title
                or item.ticket.title != title
                or article.subject != title
                or article.body != f"Synthetic test data only. {title}"
                or any(
                    getattr(item.ticket, key) != getattr(first, key)
                    for key in ("queue_id", "state_id", "priority_id", "type_id")
                )
                or article.channel_id != first.articles[0].channel_id
                or article.sender_type_id != first.articles[0].sender_type_id
            ):
                raise ValueError("Plan contains noncanonical synthetic data")
        return self


class SeedResult(SeedModel):
    confirmed: tuple[int, ...] = ()
    skipped: tuple[int, ...] = ()
    uncertain_ordinal: int | None = None
    error: str | None = None
