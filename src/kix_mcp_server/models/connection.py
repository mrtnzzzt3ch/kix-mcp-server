"""Structured diagnostic evidence without object IDs, content, credentials or raw errors."""

from typing import Literal

from pydantic import BaseModel, Field

ProbeName = Literal["tickets", "assets", "contacts", "organisations", "faq_categories"]


class EndpointCheck(BaseModel):
    name: ProbeName
    status: Literal[
        "not_checked",
        "endpoint_ok",
        "forbidden",
        "not_available",
        "authentication_failed",
        "invalid_response",
        "error",
        "deadline_exceeded",
    ] = "not_checked"
    http_status: int | None = Field(default=None, ge=100, le=599)
    sample_available: bool | None = None
    message: str | None = Field(default=None, max_length=512)


class ConnectionReport(BaseModel):
    status: Literal[
        "ok", "partial", "authentication_failed", "connection_failed", "configuration_invalid"
    ]
    api_host: str | None = Field(default=None, max_length=512)
    authenticated: bool = False
    session_cleanup_failed: bool = Field(default=False, exclude_if=lambda value: not value)
    message: str | None = Field(default=None, max_length=512)
    checks: list[EndpointCheck]
    not_probed: list[str] = Field(
        default_factory=lambda: [
            "faq_articles_legacy_update_risk",
            "links_require_source_binding",
            "object_details_and_writes",
        ]
    )
