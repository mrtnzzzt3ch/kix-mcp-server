"""Explicit allowlisted ticket reads, one short-lived session per tool call."""

import json
import logging

import httpx
from pydantic import SecretStr, ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.history import HistoryMixin
from kix_mcp_server.api.http import request_json
from kix_mcp_server.auth.session import login, logout
from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.articles import ArticleCollection, ArticlePage, build_article_page
from kix_mcp_server.models.search import TicketSearch
from kix_mcp_server.models.tickets import (
    TicketCollection,
    TicketDetails,
    TicketEnvelope,
    TicketPage,
)

logger = logging.getLogger(__name__)
TICKET_FIELDS = ",".join(
    f"Ticket.{field}"
    for field in (
        "TicketID",
        "TicketNumber",
        "Title",
        "QueueID",
        "StateID",
        "PriorityID",
        "Queue",
        "State",
        "Priority",
    )
)
TICKET_DETAIL_FIELDS = (
    TICKET_FIELDS
    + ","
    + ",".join(
        "Ticket." + field
        for field in (
            "OwnerID",
            "Owner",
            "ResponsibleID",
            "Responsible",
            "TypeID",
            "Type",
            "LockID",
            "Lock",
            "Created",
            "Changed",
        )
    )
)
ARTICLE_FIELDS = ",".join(
    f"Article.{field}"
    for field in (
        "ArticleID",
        "TicketID",
        "CreateTime",
        "Subject",
        "Body",
        "MimeType",
        "ContentType",
        "From",
        "To",
        "SenderType",
        "CustomerVisible",
    )
)


class KixClient(HistoryMixin):
    """No general-purpose request method is exposed to MCP callers."""

    def __init__(self, settings: KixSettings, *, transport: httpx.AsyncBaseTransport | None = None):
        self._settings = settings
        self._token: SecretStr | None = None
        self._actor_logins: dict[int, str | None] = {}
        self._http = httpx.AsyncClient(
            base_url=str(settings.base_url).rstrip("/") + "/",
            timeout=httpx.Timeout(settings.timeout),
            verify=True,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
            headers={"Accept": "application/json", "Accept-Encoding": "identity"},
        )

    async def __aenter__(self) -> "KixClient":
        try:
            self._token = await login(self._http, self._settings)
        except BaseException:
            await self._http.aclose()
            raise
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        try:
            if self._token is not None:
                try:
                    await logout(self._http, self._token)
                except KixError:
                    logger.warning("KIX session cleanup failed; server-side expiry is required.")
        finally:
            self._token = None
            await self._http.aclose()

    def _headers(self) -> dict[str, str]:
        if self._token is None:
            raise KixError("KIX session is not active.")
        return {"Authorization": f"Token {self._token.get_secret_value()}"}

    async def list_tickets(self, *, limit: int = 10, offset: int = 0) -> TicketPage:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or offset < 0:
            raise KixError("Expected limit 1..100 and a non-negative integer offset.")
        return await self._ticket_page(
            {
                "limit": limit,
                "offset": offset,
                "fields": TICKET_FIELDS,
                "sort": "Ticket.TicketID:numeric",
            },
            limit=limit,
            offset=offset,
        )

    async def search_tickets(self, search: TicketSearch) -> TicketPage:
        return await self._ticket_page(
            {
                "limit": search.limit,
                "offset": search.offset,
                "fields": TICKET_FIELDS,
                "sort": "Ticket.TicketID:numeric",
                "search": json.dumps(search.to_search(), ensure_ascii=True, separators=(",", ":")),
            },
            limit=search.limit,
            offset=search.offset,
        )

    async def _ticket_page(
        self, params: dict[str, str | int], *, limit: int, offset: int
    ) -> TicketPage:
        data = await request_json(
            self._http,
            "GET",
            "tickets",
            headers=self._headers(),
            params=params,
        )
        try:
            tickets = TicketCollection.model_validate(data).tickets
        except ValidationError:
            raise KixError("KIX returned an invalid ticket list.") from None
        if len(tickets) > limit:
            raise KixError("KIX returned more tickets than requested.")
        enriched = []
        for ticket in tickets:
            if any(
                getattr(ticket, field + "_name") is None for field in ("queue", "state", "priority")
            ):
                detail = await self.get_ticket(ticket.ticket_id)
                updates = {
                    field + "_name": getattr(detail, field + "_name")
                    for field in ("queue", "state", "priority")
                    if getattr(ticket, field + "_id") == getattr(detail, field + "_id")
                    and getattr(ticket, field + "_name") is None
                }
                ticket = ticket.model_copy(update=updates)
            enriched.append(ticket)
        return TicketPage(tickets=enriched, count=len(enriched), limit=limit, offset=offset)

    async def get_ticket(self, ticket_id: int) -> TicketDetails:
        if type(ticket_id) is not int or ticket_id < 1:
            raise KixError("Expected a positive integer ticket ID.")
        data = await request_json(
            self._http,
            "GET",
            f"tickets/{ticket_id}",
            headers=self._headers(),
            params={"fields": TICKET_DETAIL_FIELDS},
        )
        try:
            ticket = TicketEnvelope.model_validate(data).ticket
        except ValidationError:
            raise KixError("KIX returned an invalid ticket.") from None
        if ticket.ticket_id != ticket_id:
            raise KixError("KIX returned a different ticket than requested.")
        return ticket

    async def list_articles(
        self, ticket_id: int, *, limit: int = 10, offset: int = 0, max_body_chars: int = 4000
    ) -> ArticlePage:
        if type(ticket_id) is not int or ticket_id < 1:
            raise KixError("Expected a positive integer ticket ID.")
        if (
            type(limit) is not int
            or type(offset) is not int
            or type(max_body_chars) is not int
            or not 1 <= limit <= 20
            or offset < 0
            or not 200 <= max_body_chars <= 20000
        ):
            raise KixError("Expected limit 1..20, non-negative offset and body size 200..20000.")
        data = await request_json(
            self._http,
            "GET",
            f"tickets/{ticket_id}/articles",
            headers=self._headers(),
            params={
                "limit": limit,
                "offset": offset,
                "fields": ARTICLE_FIELDS,
                "sort": "Article.CreateTime:datetime,Article.ArticleID:numeric",
            },
        )
        try:
            articles = ArticleCollection.model_validate(data).articles
        except ValidationError:
            raise KixError("KIX returned an invalid article list.") from None
        if len(articles) > limit:
            raise KixError("KIX returned more articles than requested.")
        if any(article.ticket_id != ticket_id for article in articles):
            raise KixError("KIX returned an article belonging to a different ticket.")
        return build_article_page(
            articles, ticket_id=ticket_id, limit=limit, offset=offset, max_body_chars=max_body_chars
        )
