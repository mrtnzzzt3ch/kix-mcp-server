"""Frozen intake provenance codec for saved version-0.22/0.23 plans."""

from typing import Self

from pydantic import Field, field_validator, model_validator

from kix_mcp_server.models.asset_guards import AssetPath, Digest, selected_paths
from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.legacy_intake import Evidence, FactKey, Source, Subject


class AssetIntakeProvenance(StrictModel):
    manifest_sha256: Digest
    binding_sha256: Digest
    comparison_sha256: Digest
    selection_sha256: Digest
    source: Source
    subject: Subject
    selected_fields: dict[FactKey, AssetPath] = Field(min_length=1, max_length=16)
    evidence: dict[FactKey, Evidence] = Field(min_length=1, max_length=16)
    _paths = field_validator("selected_fields")(selected_paths)

    @model_validator(mode="after")
    def complete_selected_evidence(self) -> Self:
        if (
            self.source.run_status != "complete"
            or self.selected_fields.keys() != self.evidence.keys()
            or any(e.kind == "O" for e in self.evidence.values())
        ):
            raise ValueError("Intake provenance requires complete selected evidence")
        return self
