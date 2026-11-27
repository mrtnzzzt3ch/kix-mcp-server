"""Local diagnostic response contract."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class ServerInfo(BaseModel):
    """Server readiness describes local execution, never KIX health."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    version: str
    status: Literal["ready"] = "ready"
    transport: Literal["stdio"] = "stdio"
    kix_connection: Literal["not_checked"] = "not_checked"
