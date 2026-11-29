"""Optional producer-neutral declarations; references are data, never fetched or trusted."""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, Field, field_validator, model_validator

from kix_mcp_server.models.asset_guards import AssetPath, selected_paths
from kix_mcp_server.models.base import StrictModel

Identifier = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9._-]{0,63}$")]
Reference = Annotated[
    str,
    Field(
        min_length=1,
        max_length=2048,
        pattern=r"^[^\s\x00-\x1f\x7f](?:[^\x00-\x1f\x7f]*[^\s\x00-\x1f\x7f])?$",
    ),
]


def offset_time(value: str) -> str:
    if datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is None:
        raise ValueError("Timestamp requires an offset")
    return value


Timestamp = Annotated[str, Field(max_length=40), AfterValidator(offset_time)]


class ProvenanceSource(StrictModel):
    producer: Identifier
    reference: Reference
    revision: Reference
    observed_at: Timestamp
    run_status: Literal["complete"]


class ProvenanceSubject(StrictModel):
    namespace: Identifier
    key: Identifier


class ChangeEvidence(StrictModel):
    method: Identifier
    reference: Reference
    observed_at: Timestamp


class ChangeProvenance(StrictModel):
    source: ProvenanceSource
    subject: ProvenanceSubject
    selected_fields: dict[Identifier, AssetPath] = Field(min_length=1, max_length=16)
    evidence: dict[Identifier, ChangeEvidence] = Field(min_length=1, max_length=16)
    _paths = field_validator("selected_fields")(selected_paths)

    @model_validator(mode="after")
    def matching_evidence(self) -> Self:
        if self.selected_fields.keys() != self.evidence.keys():
            raise ValueError("Each selected field requires its own declared evidence")
        return self
