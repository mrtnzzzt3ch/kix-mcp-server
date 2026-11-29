"""Fixed FAQ GETs, gated because upstream FAQGet can backfill missing legacy numbers."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.contacts import positive_id
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.faq_config import check_enabled
from kix_mcp_server.models.contacts import ContactPageRequest
from kix_mcp_server.models.faq import FAQDetails, FAQPage, FAQSearch, FAQSummary, RawFAQ, render_faq

FAQ_FIELDS = ",".join(
    "FAQArticle." + k
    for k in (
        "ID",
        "Number",
        "Title",
        "CategoryID",
        "Language",
        "Approved",
        "CustomerVisible",
        "ValidID",
    )
)
DETAIL_FIELDS = (
    FAQ_FIELDS + ",FAQArticle.ContentType,FAQArticle.Field1,FAQArticle.Field2,FAQArticle.Field3"
)


class FAQClient(SessionClient):
    async def list_articles(self, *, limit=10, offset=0) -> FAQPage:
        check_enabled()
        try:
            page = ContactPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError("Expected FAQ limit 1..100 and non-negative integer offset.") from None
        return await self._faq_page(page)

    async def search_articles(self, search: FAQSearch) -> FAQPage:
        check_enabled()
        return await self._faq_page(search)

    async def _faq_page(self, page) -> FAQPage:
        params = dict(
            limit=page.limit, offset=page.offset, fields=FAQ_FIELDS, sort="FAQArticle.ID:numeric"
        )
        if isinstance(page, FAQSearch):
            params["search"] = json.dumps(page.to_search(), separators=(",", ":"))
        data = await request_json(
            self._http, "GET", "faq/articles", headers=self._headers(), params=params
        )
        try:
            raw = data["FAQArticle"]
            if not isinstance(raw, list) or len(raw) > page.limit:
                raise ValueError("Invalid FAQ page")
            articles = [FAQSummary.model_validate(a) for a in raw]
            ids = [a.article_id for a in articles]
            if ids != sorted(set(ids)):
                raise ValueError("Invalid FAQ ordering")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid FAQ page.") from None
        return FAQPage(articles=articles, count=len(articles), limit=page.limit, offset=page.offset)

    async def get_article(self, article_id: int, *, max_body_chars=4000) -> FAQDetails:
        check_enabled()
        positive_id(article_id)
        if type(max_body_chars) is not int or not 1 <= max_body_chars <= 20000:
            raise KixError("Expected max_body_chars 1..20000.")
        data = await request_json(
            self._http,
            "GET",
            f"faq/articles/{article_id}",
            headers=self._headers(),
            params={"fields": DETAIL_FIELDS},
        )
        try:
            raw = RawFAQ.model_validate(data["FAQArticle"])
            summary = FAQSummary.model_validate(data["FAQArticle"])
            if raw.article_id != article_id:
                raise ValueError("FAQ binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or mismatched FAQ article.") from None
        return render_faq(raw, summary, max_body_chars)
