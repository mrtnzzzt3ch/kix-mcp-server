"""Explicit local export review and read-target binding; neither grants business writes."""

from typing import Annotated, Self

from pydantic import Field, HttpUrl, field_validator, model_validator

from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.asset_schema import PATH
from kix_mcp_server.models.cmdb_intake import Evidence, FactKey, IntakeModel, Source, Subject

Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
One = Annotated[int, Field(ge=1, le=1)]
SourcePath = Annotated[str, Field(pattern=r"^ci(?:\.[A-Za-z][A-Za-z0-9_]{0,63}){1,2}$")]
AssetPath = Annotated[str, Field(min_length=1, max_length=256)]


class ExportReview(IntakeModel):
    review_version: One
    source_sha256: Digest
    source: Source
    subject: Subject
    field_map: dict[FactKey, SourcePath] = Field(min_length=1, max_length=16)
    evidence: dict[FactKey, Evidence] = Field(default_factory=dict, max_length=16)

    @model_validator(mode="after")
    def review_scope(self) -> Self:
        if self.source.kind != "systemanalyse":
            raise ValueError("Expected systemanalyse producer")
        if len(set(self.field_map.values())) != len(self.field_map):
            raise ValueError("Duplicate source paths")
        if not self.evidence.keys() <= self.field_map.keys():
            raise ValueError("Unmapped evidence")
        return self


class AssetBinding(IntakeModel):
    binding_version: One
    manifest_sha256: Digest
    subject: Subject
    target_url: HttpUrl
    asset_id: int = Field(gt=0)
    asset_number: str = Field(min_length=1, max_length=256, pattern=r"^[^\x00-\x1f\x7f]+$")
    class_id: int = Field(gt=0)
    fields: dict[FactKey, AssetPath] = Field(min_length=1, max_length=16)

    _url = field_validator("target_url")(KixSettings.validate_base_url)

    @field_validator("fields")
    @classmethod
    def target_paths(cls, value):
        if len(set(value.values())) != len(value) or any(
            not PATH.fullmatch(p) for p in value.values()
        ):
            raise ValueError("Invalid or duplicate asset field paths")
        return value
