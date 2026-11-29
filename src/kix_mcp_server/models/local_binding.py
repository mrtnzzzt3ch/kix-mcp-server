"""Optional local workspace binding; absent fields retain historical proposal digests."""

from pydantic import Field

from kix_mcp_server.models.base import StrictModel


class LocalPlanBinding(StrictModel):
    workspace_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    context_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    profile_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
