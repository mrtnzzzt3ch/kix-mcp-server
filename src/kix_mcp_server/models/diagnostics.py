"""Local diagnostic response contract."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ResearchContextInfo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    context_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    mode: Literal["research", "combined"] = "research"
    business_writes: Literal["blocked", "independent_local_approval_required"] = "blocked"


class ServerInfo(BaseModel):
    """Server readiness describes local execution, never KIX health."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    version: str
    status: Literal["ready"] = "ready"
    transport: Literal["stdio"] = "stdio"
    kix_connection: Literal["not_checked"] = "not_checked"

    context: ResearchContextInfo | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
