"""Bounded history reads and timeline composition within an existing session."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.articles import PAGE_BODY_BUDGET
from kix_mcp_server.models.history import (
    HistoryCollection,
    HistoryEntry,
    HistoryPage,
    SourceProgress,
    TicketTimeline,
    TimelineEntry,
)

HISTORY_FIELDS = ",".join(
    "History." + field
    for field in (
        "HistoryID",
        "TicketID",
        "ArticleID",
        "CreateBy",
        "CreateTime",
        "HistoryType",
        "HistoryTypeID",
        "Name",
        "OwnerID",
        "PriorityID",
        "QueueID",
        "StateID",
        "TypeID",
    )
)


class UserIdentity(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)
    user_id: int = Field(validation_alias="UserID", gt=0)
    login: str = Field(validation_alias="UserLogin", min_length=1, max_length=256)


class HistoryMixin:
    """Used only by KixClient; no arbitrary endpoint is exposed."""

    async def _history_records(self, ticket_id, limit, offset):
        data = await request_json(
            self._http,
            "GET",
            f"tickets/{ticket_id}/history",
            headers=self._headers(),
            params={
                "limit": limit,
                "offset": offset,
                "fields": HISTORY_FIELDS,
                "sort": "History.HistoryID:numeric",
            },
        )
        try:
            entries = HistoryCollection.model_validate(data).entries
        except ValidationError:
            raise KixError("KIX returned an invalid history list.") from None
        ids = [entry.history_id for entry in entries]
        if len(entries) > limit or ids != sorted(set(ids)):
            raise KixError("KIX returned an oversized, duplicate or unordered history page.")
        if any(entry.ticket_id != ticket_id for entry in entries):
            raise KixError("KIX returned history belonging to a different ticket.")
        return entries

    async def _actor_login(self, actor_id):
        try:
            data = await request_json(
                self._http,
                "GET",
                f"system/users/{actor_id}",
                headers=self._headers(),
                params={"fields": "User.UserID,User.UserLogin"},
            )
            user = UserIdentity.model_validate(data.get("User"))
            if user.user_id != actor_id:
                return None
            return user.login
        except (KixError, ValidationError):
            return None

    async def list_history(
        self, ticket_id: int, *, limit: int = 50, offset: int = 0
    ) -> HistoryPage:
        if (
            type(ticket_id) is not int
            or ticket_id < 1
            or type(limit) is not int
            or not 1 <= limit <= 100
            or type(offset) is not int
            or offset < 0
        ):
            raise KixError("Expected positive ticket ID, limit 1..100 and non-negative offset.")
        records = await self._history_records(ticket_id, limit, offset)
        # Separate one-row lookahead keeps every response within the documented page cap.
        more = await self._history_records(ticket_id, 1, offset + len(records))
        if more and (not records or more[0].history_id <= records[-1].history_id):
            raise KixError("KIX history pagination did not advance; retry the research.")
        actors = self._actor_logins
        entries = []
        for record in records:
            if record.actor_id not in actors:
                # Bound optional lookups; no extra permissions are required for basic history.
                actors[record.actor_id] = (
                    await self._actor_login(record.actor_id) if len(actors) < 20 else None
                )
            entries.append(
                HistoryEntry(
                    **record.model_dump(exclude={"history_type_id", "type_id", "description"}),
                    actor_login=actors[record.actor_id],
                    description=record.description[:1000],
                    description_truncated=len(record.description) > 1000,
                )
            )
        return HistoryPage(
            ticket_id=ticket_id,
            entries=entries,
            count=len(entries),
            limit=limit,
            offset=offset,
            has_more=bool(more),
            next_offset=offset + len(records) if more else None,
            actor_names_complete=all(entry.actor_login is not None for entry in entries),
        )

    async def get_timeline(
        self,
        ticket_id: int,
        *,
        max_pages: int = 3,
        history_offset: int = 0,
        article_offset: int = 0,
        max_body_chars: int = 4000,
    ) -> TicketTimeline:
        if (
            type(ticket_id) is not int
            or ticket_id < 1
            or type(max_pages) is not int
            or not 1 <= max_pages <= 5
            or type(history_offset) is not int
            or history_offset < 0
            or type(article_offset) is not int
            or article_offset < 0
            or type(max_body_chars) is not int
            or not 200 <= max_body_chars <= 20000
        ):
            raise KixError(
                "Invalid timeline bounds: pages 1..5, positive ID, non-negative offsets, "
                "body size 200..20000."
            )
        histories, articles = [], []
        h_more = a_more = True
        h_cursor, a_cursor = history_offset, article_offset
        for _ in range(max_pages):
            if h_more:
                page = await self.list_history(ticket_id, limit=100, offset=h_cursor)
                if (
                    histories
                    and page.entries
                    and page.entries[0].history_id <= histories[-1].history_id
                ):
                    raise KixError("KIX history pages overlap; retry the research.")
                histories.extend(page.entries)
                h_cursor += page.count
                h_more = page.has_more
            if a_more:
                page = await self.list_articles(
                    ticket_id, limit=20, offset=a_cursor, max_body_chars=max_body_chars
                )
                articles.extend(page.articles)
                a_cursor += page.count
                lookahead = await self.list_articles(
                    ticket_id, limit=1, offset=a_cursor, max_body_chars=200
                )
                a_more = bool(lookahead.articles)
                if a_more and not page.articles:
                    raise KixError("KIX article pagination did not advance; retry the research.")
                if a_more and lookahead.articles[0].article_id in {
                    item.article_id for item in articles
                }:
                    raise KixError("KIX article pages overlap; retry the research.")
            if not (h_more or a_more):
                break
        ids = [article.article_id for article in articles]
        if len(ids) != len(set(ids)):
            raise KixError("KIX article pages overlap; retry the research.")
        entries = [
            TimelineEntry(kind="history", created_at=item.created_at, history=item)
            for item in histories
        ]
        remaining = PAGE_BODY_BUDGET
        for item in articles:
            selected = item.body[:remaining]
            remaining -= len(selected)
            item = item.model_copy(
                update={
                    "body": selected,
                    "body_truncated": item.body_truncated or selected != item.body,
                }
            )
            entries.append(TimelineEntry(kind="article", created_at=item.created_at, article=item))
        try:
            entries.sort(
                key=lambda entry: (
                    datetime.strptime(entry.created_at, "%Y-%m-%d %H:%M:%S"),
                    entry.kind,
                    entry.article.article_id if entry.article else entry.history.history_id,
                )
            )
        except ValueError:
            raise KixError("KIX returned an invalid timeline timestamp.") from None
        return TicketTimeline(
            ticket_id=ticket_id,
            entries=entries,
            history=SourceProgress(
                count=len(histories),
                offset=history_offset,
                has_more=h_more,
                next_offset=h_cursor,
            ),
            articles=SourceProgress(
                count=len(articles),
                offset=article_offset,
                has_more=a_more,
                next_offset=a_cursor,
            ),
            pagination_complete=not (h_more or a_more),
            content_complete=all(not e.description_truncated for e in histories)
            and all(
                e.article.body_available and not e.article.body_truncated
                for e in entries
                if e.article is not None
            ),
            actor_names_complete=all(e.actor_login is not None for e in histories),
            starts_at_beginning=history_offset == article_offset == 0,
        )
