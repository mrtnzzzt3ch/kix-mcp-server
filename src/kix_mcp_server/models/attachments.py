"""Only inert attachment metadata; discard content and bearer download tokens."""

from pydantic import BaseModel, ConfigDict, Field


class AttachmentMetadata(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    attachment_id: int = Field(validation_alias="ID", gt=0)
    filename: str | None = Field(default=None, validation_alias="Filename", max_length=4096)
    content_type: str | None = Field(default=None, validation_alias="ContentType", max_length=1024)
    size_bytes: int | None = Field(default=None, validation_alias="FilesizeRaw", ge=0)


class AttachmentPage(BaseModel):
    ticket_id: int
    article_id: int
    attachments: list[AttachmentMetadata]
    count: int
    limit: int
    offset: int
