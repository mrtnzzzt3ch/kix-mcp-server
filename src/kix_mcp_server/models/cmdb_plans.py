"""Local source decisions, read guards and digest-bound intake provenance."""

from typing import Literal, Self

from pydantic import Field, HttpUrl, field_validator, model_validator

from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.cmdb_intake import Evidence, FactKey, IntakeModel, Source, Subject
from kix_mcp_server.models.cmdb_reconcile import AssetBinding, AssetPath, Digest, One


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


class AssetPreparationGuard(StrictModel):
    target_url: HttpUrl
    writer_login: str = Field(min_length=1, max_length=256)
    asset_id: int = Field(gt=0)
    asset_number: str = Field(min_length=1, max_length=256)
    class_id: int = Field(gt=0)
    version_id: int = Field(gt=0)
    definition_id: int = Field(gt=0)
    schema_sha256: Digest
    state_sha256: Digest
    data_sha256: Digest
    _url = field_validator("target_url")(KixSettings.validate_base_url)
    _login = field_validator("writer_login")(KixSettings.validate_username)


class AssetIntakeProvenance(StrictModel):
    manifest_sha256: Digest
    binding_sha256: Digest
    comparison_sha256: Digest
    selection_sha256: Digest
    source: Source
    subject: Subject
    selected_fields: dict[FactKey, AssetPath] = Field(min_length=1, max_length=16)
    evidence: dict[FactKey, Evidence] = Field(min_length=1, max_length=16)
    _paths = field_validator("selected_fields")(AssetBinding.target_paths)

    @model_validator(mode="after")
    def complete_selected_evidence(self) -> Self:
        if (
            self.source.run_status != "complete"
            or self.selected_fields.keys() != self.evidence.keys()
            or any(e.kind == "O" for e in self.evidence.values())
        ):
            raise ValueError("Intake provenance requires complete selected evidence")
        return self
