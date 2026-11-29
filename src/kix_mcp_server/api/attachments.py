"""One fixed metadata collection; backend checks article-to-ticket membership."""

from pydantic import ValidationError

from kix_mcp_server.api.contacts import positive_id
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.attachment_config import check_enabled
from kix_mcp_server.models.attachments import AttachmentMetadata, AttachmentPage
from kix_mcp_server.models.contacts import ContactPageRequest

ATTACHMENT_FIELDS = ",".join(
    "Attachment." + k for k in ("ID", "Filename", "ContentType", "FilesizeRaw")
)


class AttachmentClient(SessionClient):
    async def list_attachments(
        self, ticket_id: int, article_id: int, *, limit=10, offset=0
    ) -> AttachmentPage:
        check_enabled()
        positive_id(ticket_id)
        positive_id(article_id)
        try:
            page = ContactPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError(
                "Expected attachment limit 1..100 and non-negative integer offset."
            ) from None
        data = await request_json(
            self._http,
            "GET",
            f"tickets/{ticket_id}/articles/{article_id}/attachments",
            headers=self._headers(),
            params=dict(
                fields=ATTACHMENT_FIELDS,
                sort="Attachment.ID:numeric",
                limit=page.limit,
                offset=page.offset,
            ),
        )
        try:
            raw = data["Attachment"]
            if not isinstance(raw, list) or len(raw) > page.limit:
                raise ValueError("Invalid attachment page")
            rows = [AttachmentMetadata.model_validate(row) for row in raw]
            ids = [row.attachment_id for row in rows]
            if ids != sorted(set(ids)):
                raise ValueError("Duplicate or unsorted attachments")
        except (KeyError, ValueError):
            raise KixError("KIX returned invalid attachment metadata.") from None
        return AttachmentPage(
            ticket_id=ticket_id,
            article_id=article_id,
            attachments=rows,
            count=len(rows),
            limit=page.limit,
            offset=page.offset,
        )
