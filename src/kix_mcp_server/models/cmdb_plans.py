"""Local source decisions, read guards and digest-bound intake provenance."""

from typing import Literal

from pydantic import Field, field_validator

from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.asset_guards import AssetPreparationGuard as AssetPreparationGuard
from kix_mcp_server.models.cmdb_intake import FactKey, IntakeModel
from kix_mcp_server.models.cmdb_reconcile import Digest, One
from kix_mcp_server.models.legacy_provenance import AssetIntakeProvenance as AssetIntakeProvenance


class DeltaSelection(IntakeModel):
    selection_version: One
    manifest_sha256: Digest
    binding_sha256: Digest
    comparison_sha256: Digest
    writer_login: str = Field(min_length=1, max_length=256)
    decisions: dict[FactKey, Literal["fill", "replace_conflict"]] = Field(
        min_length=1, max_length=16
    )
    _login = field_validator("writer_login")(KixSettings.validate_username)
