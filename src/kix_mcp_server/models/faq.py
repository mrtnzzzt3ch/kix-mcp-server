"""Minimal FAQ metadata and bounded plain-text sections with explicit availability."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from kix_mcp_server.models.articles import plain_text
from kix_mcp_server.models.contacts import ContactPageRequest

FAQ_BODY_BUDGET = 20_000


class FAQSummary(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    article_id: int = Field(validation_alias="ID", gt=0)
    number: str | None = Field(default=None, validation_alias="Number", max_length=256)
    title: str | None = Field(default=None, validation_alias="Title", max_length=4096)
    category_id: int | None = Field(default=None, validation_alias="CategoryID", ge=0)
    language: str | None = Field(default=None, validation_alias="Language", max_length=128)
    approved: int | None = Field(default=None, validation_alias="Approved", ge=0, le=1)
    customer_visible: int | None = Field(
        default=None, validation_alias="CustomerVisible", ge=0, le=1
    )
    valid_id: int | None = Field(default=None, validation_alias="ValidID", ge=0)


class RawFAQ(FAQSummary):
    content_type: str | None = Field(default=None, validation_alias="ContentType", max_length=256)
    field1: str | None = Field(default=None, validation_alias="Field1", max_length=2 * 1024 * 1024)
    field2: str | None = Field(default=None, validation_alias="Field2", max_length=2 * 1024 * 1024)
    field3: str | None = Field(default=None, validation_alias="Field3", max_length=2 * 1024 * 1024)


class FAQPage(BaseModel):
    articles: list[FAQSummary]
    count: int
    limit: int
    offset: int


class FAQSection(BaseModel):
    field: Literal["Field1", "Field2", "Field3"]
    text: str | None
    status: Literal["available", "missing", "unsupported_content_type"]
    truncated: bool = False


class FAQDetails(BaseModel):
    article: FAQSummary
    content_type: str | None
    sections: list[FAQSection]
    body_budget_exhausted: bool


class FAQSearch(ContactPageRequest):
    query: str | None = Field(default=None, max_length=200)
    number: str | None = Field(default=None, max_length=256)
    category_id: int | None = Field(default=None, gt=0)

    @field_validator("query", "number")
    @classmethod
    def printable(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value or not value.isprintable():
            raise ValueError("Expected printable search text")
        return value

    @model_validator(mode="after")
    def condition(self) -> Self:
        if self.query is None and self.number is None and self.category_id is None:
            raise ValueError("At least one FAQ condition is required")
        return self

    def to_search(self) -> dict:
        conditions = []
        if self.query is not None:
            conditions.append(dict(Field="Title", Operator="CONTAINS", Value=self.query))
        if self.number is not None:
            conditions.append(dict(Field="Number", Operator="EQ", Value=self.number))
        if self.category_id is not None:
            conditions.append(
                dict(Field="CategoryID", Operator="EQ", Type="NUMERIC", Value=self.category_id)
            )
        return {"FAQArticle": {"AND": conditions}}


def render_faq(raw: RawFAQ, summary: FAQSummary, max_body_chars: int) -> FAQDetails:
    remaining = FAQ_BODY_BUDGET
    sections = []
    for key in ("Field1", "Field2", "Field3"):
        body = getattr(raw, key.lower())
        if body is None:
            sections.append(FAQSection(field=key, text=None, status="missing"))
            continue
        text, available = plain_text(body, raw.content_type or "")
        if not available:
            sections.append(FAQSection(field=key, text=None, status="unsupported_content_type"))
            continue
        size = min(max_body_chars, remaining)
        selected = text[:size]
        remaining -= len(selected)
        sections.append(
            FAQSection(
                field=key, text=selected, status="available", truncated=len(text) > len(selected)
            )
        )
    return FAQDetails(
        article=summary,
        content_type=raw.content_type,
        sections=sections,
        body_budget_exhausted=remaining == 0,
    )
