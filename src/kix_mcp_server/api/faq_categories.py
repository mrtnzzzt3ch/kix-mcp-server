"""Fixed category metadata GETs; deliberately no Articles/SubCategories include."""

from pydantic import ValidationError

from kix_mcp_server.api.contacts import positive_id
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.models.contacts import ContactPageRequest
from kix_mcp_server.models.faq_categories import FAQCategory, FAQCategoryPage

CATEGORY_FIELDS = ",".join(
    "FAQCategory." + k for k in ("ID", "Name", "Fullname", "ParentID", "ValidID")
)


class FAQCategoryClient(SessionClient):
    async def list_categories(self, *, limit=10, offset=0) -> FAQCategoryPage:
        try:
            page = ContactPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError(
                "Expected category limit 1..100 and non-negative integer offset."
            ) from None
        data = await request_json(
            self._http,
            "GET",
            "system/faq/categories",
            headers=self._headers(),
            params={
                "fields": CATEGORY_FIELDS,
                "limit": page.limit,
                "offset": page.offset,
                "sort": "FAQCategory.ID:numeric",
            },
        )
        try:
            raw = data["FAQCategory"]
            if not isinstance(raw, list) or len(raw) > page.limit:
                raise ValueError("Invalid category page")
            categories = [FAQCategory.model_validate(c) for c in raw]
            ids = [c.category_id for c in categories]
            if ids != sorted(set(ids)):
                raise ValueError("Duplicate or unsorted categories")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid FAQ category page.") from None
        return FAQCategoryPage(
            categories=categories, count=len(categories), limit=page.limit, offset=page.offset
        )

    async def get_category(self, category_id: int) -> FAQCategory:
        positive_id(category_id)
        data = await request_json(
            self._http,
            "GET",
            f"system/faq/categories/{category_id}",
            headers=self._headers(),
            params={"fields": CATEGORY_FIELDS},
        )
        try:
            category = FAQCategory.model_validate(data["FAQCategory"])
            if category.category_id != category_id:
                raise ValueError("Category binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or mismatched FAQ category.") from None
        return category
