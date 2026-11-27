"""Bounded article projection and inert HTML-to-text conversion; no external fetching."""

from html.parser import HTMLParser

from pydantic import BaseModel, ConfigDict, Field

PAGE_BODY_BUDGET = 50_000


class _TextExtractor(HTMLParser):
    """Render text only; omit active/non-content elements and all HTML attributes."""

    suppressed_tags = frozenset({"script", "style", "head", "iframe", "object", "template"})
    line_tags = frozenset({"p", "div", "br", "li", "tr", "h1", "h2", "h3", "blockquote", "pre"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.suppressed: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.suppressed_tags:
            self.suppressed.append(tag)
        if not self.suppressed and tag in self.line_tags:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self.suppressed:
            if tag == self.suppressed[-1]:
                self.suppressed.pop()
        elif tag in self.line_tags:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.suppressed:
            self.parts.append(data)


def plain_text(body: str, mime_type: str) -> tuple[str, bool]:
    """Return Unicode text and availability; do not expose non-text payloads."""
    mime = mime_type.split(";", 1)[0].strip().lower()
    if mime == "text/plain":
        return body.replace("\r\n", "\n").replace("\r", "\n"), True
    if mime != "text/html":
        return "", False
    parser = _TextExtractor()
    parser.feed(body)
    parser.close()
    text = "\n".join(line.strip() for line in "".join(parser.parts).splitlines() if line.strip())
    return text, True


class RawArticle(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)

    article_id: int = Field(validation_alias="ArticleID", gt=0)
    ticket_id: int = Field(validation_alias="TicketID", gt=0)
    created_at: str = Field(validation_alias="CreateTime", max_length=128)
    subject: str = Field(validation_alias="Subject", max_length=4096)
    body: str = Field(validation_alias="Body", max_length=2 * 1024 * 1024)
    mime_type: str = Field(default="", validation_alias="MimeType", max_length=256)
    content_type: str = Field(default="text/plain", validation_alias="ContentType", max_length=256)
    from_address: str = Field(default="", validation_alias="From", max_length=4096)
    to_address: str = Field(default="", validation_alias="To", max_length=4096)
    sender_type: str = Field(default="", validation_alias="SenderType", max_length=256)
    customer_visible: int = Field(default=0, validation_alias="CustomerVisible", ge=0, le=1)


class ArticleCollection(BaseModel):
    articles: list[RawArticle] = Field(validation_alias="Article", max_length=20)


class ArticleText(BaseModel):
    article_id: int
    ticket_id: int
    created_at: str
    subject: str
    from_address: str
    to_address: str
    sender_type: str
    customer_visible: bool
    mime_type: str
    body: str
    body_available: bool
    body_truncated: bool


class ArticlePage(BaseModel):
    ticket_id: int
    articles: list[ArticleText]
    count: int
    limit: int
    offset: int
    body_budget_exhausted: bool


def build_article_page(
    articles: list[RawArticle], *, ticket_id: int, limit: int, offset: int, max_body_chars: int
) -> ArticlePage:
    remaining = PAGE_BODY_BUDGET
    result = []
    for article in articles:
        mime_type = article.mime_type or article.content_type
        body, available = plain_text(article.body, mime_type)
        length = min(max_body_chars, remaining)
        selected = body[:length]
        remaining -= len(selected)
        result.append(
            ArticleText(
                article_id=article.article_id,
                ticket_id=article.ticket_id,
                created_at=article.created_at,
                subject=article.subject,
                from_address=article.from_address,
                to_address=article.to_address,
                sender_type=article.sender_type,
                customer_visible=bool(article.customer_visible),
                mime_type=mime_type,
                body=selected,
                body_available=available,
                body_truncated=len(selected) < len(body),
            )
        )
    return ArticlePage(
        ticket_id=ticket_id,
        articles=result,
        count=len(result),
        limit=limit,
        offset=offset,
        body_budget_exhausted=remaining == 0,
    )
