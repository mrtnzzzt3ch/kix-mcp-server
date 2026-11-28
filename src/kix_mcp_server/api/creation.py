"""Shared fixed ticket creation contract for independently authorized write flows."""

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from kix_mcp_server.api.client import ARTICLE_FIELDS, KixClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.creation import TicketCreatePayload


class _Created(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)
    ticket_id: int = Field(validation_alias="TicketID", gt=0)


class _CreatedArticle(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)
    article_id: int = Field(validation_alias="ArticleID", gt=0)
    ticket_id: int = Field(validation_alias="TicketID", gt=0)
    customer_visible: int = Field(validation_alias="CustomerVisible", ge=0, le=0)
    subject: str = Field(validation_alias="Subject", max_length=128)
    body: str = Field(validation_alias="Body", max_length=2000)
    mime_type: str | None = Field(default=None, validation_alias="MimeType", max_length=256)
    content_type: str | None = Field(default=None, validation_alias="ContentType", max_length=256)


class _CreatedArticles(BaseModel):
    articles: list[_CreatedArticle] = Field(validation_alias="Article", max_length=2)


class TicketCreateClient(KixClient):
    async def create_ticket(self, payload: TicketCreatePayload) -> int:
        data = await request_json(
            self._http,
            "POST",
            "tickets",
            expected=201,
            headers=self._headers(),
            json={"Ticket": payload.model_dump(mode="json", by_alias=True)},
        )
        try:
            return _Created.model_validate(data).ticket_id
        except ValidationError:
            raise KixError("KIX creation result is uncertain: invalid ticket ID.") from None

    async def verify_created_ticket(self, ticket_id: int, payload: TicketCreatePayload) -> bool:
        detail = await self.get_ticket(ticket_id)
        if detail.title != payload.title or any(
            getattr(detail, key) != getattr(payload, key)
            for key in ("queue_id", "state_id", "priority_id", "type_id")
        ):
            return False
        data = await request_json(
            self._http,
            "GET",
            f"tickets/{ticket_id}/articles",
            headers=self._headers(),
            params={
                "limit": 2,
                "offset": 0,
                "fields": ARTICLE_FIELDS,
                "sort": "Article.CreateTime:datetime,Article.ArticleID:numeric",
            },
        )
        try:
            articles = _CreatedArticles.model_validate(data).articles
        except ValidationError:
            return False
        if len(articles) != 1:
            return False
        article = articles[0]
        expected = payload.articles[0]
        mime = (article.mime_type or article.content_type or "").split(";", 1)[0].strip().lower()
        return (
            article.ticket_id == ticket_id
            and mime == "text/plain"
            and article.subject == expected.subject
            and article.body == expected.body
        )
