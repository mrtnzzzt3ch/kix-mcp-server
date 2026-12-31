"""Private asset plans; public previews deliberately exclude unselected preserved values."""

from typing import Literal

from pydantic import Field, HttpUrl, JsonValue, field_validator, model_validator

from kix_mcp_server.models.asset_choices import ChoiceGuard
from kix_mcp_server.models.asset_contact_writes import ContactGuard
from kix_mcp_server.models.asset_references import ReferenceGuard
from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.legacy_provenance import AssetIntakeProvenance
from kix_mcp_server.models.local_binding import LocalPlanBinding
from kix_mcp_server.models.provenance import ChangeProvenance
from kix_mcp_server.models.write_plans import NoteResolution


class AssetVersionPayload(StrictModel):
    Name: str = Field(min_length=1, max_length=128)
    DeplStateID: int = Field(gt=0)
    InciStateID: int = Field(gt=0)
    Data: dict[str, JsonValue]

    @field_validator("Name")
    @classmethod
    def printable_name(cls, value):
        if not value.strip() or not value.isprintable():
            raise ValueError("Expected a non-empty printable asset name")
        return value


class AssetProposal(StrictModel):
    local_binding: LocalPlanBinding | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    cmdb_policy_digest: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda value: value is None
    )
    operation: Literal["create_asset", "update_asset"]
    plan_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    target_url: HttpUrl
    writer_login: str
    expires_at: int
    class_id: int = Field(gt=0)
    definition_id: int = Field(gt=0)
    schema_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    allowed_fields: tuple[str, ...]
    asset_id: int | None = Field(default=None, gt=0)
    before_state: dict[str, JsonValue] | None = None
    before_data_hash: str | None = None
    payload: AssetVersionPayload
    changes: dict[str, dict[str, JsonValue]]
    choice_guard: ChoiceGuard | None = Field(default=None, exclude_if=lambda value: value is None)
    contact_guard: ContactGuard | None = Field(default=None, exclude_if=lambda value: value is None)
    reference_guard: ReferenceGuard | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    intake: AssetIntakeProvenance | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    provenance: ChangeProvenance | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def intake_scope(self):
        if self.intake is not None and self.provenance is not None:
            raise ValueError("Choose one provenance format")
        metadata = self.intake if self.intake is not None else self.provenance
        if metadata is not None and (
            self.operation != "update_asset"
            or self.before_state is None
            or self.asset_id is None
            or set(self.changes) != set(metadata.selected_fields.values())
        ):
            raise ValueError("Intake proposals contain only selected attribute updates")
        if metadata is not None:
            if (
                self.payload.Name != self.before_state.get("name")
                or self.payload.DeplStateID != self.before_state.get("deployment_state_id")
                or self.payload.InciStateID != self.before_state.get("incident_state_id")
            ):
                raise ValueError("Intake proposals preserve root metadata")
            for path in metadata.selected_fields.values():
                value = self.payload.Data
                for part in path.split("."):
                    if not isinstance(value, dict) or part not in value:
                        raise ValueError("Intake selected payload path is missing")
                    value = value[part]
                if (
                    set(self.changes[path]) != {"before", "after"}
                    or value != self.changes[path]["after"]
                ):
                    raise ValueError("Intake selected payload differs from displayed changes")
        return self


class AssetReceipt(StrictModel):
    operation: Literal["create_asset", "update_asset"]
    plan_id: str
    asset_id: int = Field(gt=0)
    asset_number: str = Field(max_length=256)
    version_id: int = Field(gt=0)
    replayed: bool = False


class StoredAssetPlan(StrictModel):
    proposal: AssetProposal
    status: Literal["planned", "pending", "confirmed", "closed_not_written"] = "planned"
    asset_id: int | None = Field(default=None, gt=0)
    receipt: AssetReceipt | None = None
    receipt_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    resolution: NoteResolution | None = Field(default=None, exclude_if=lambda value: value is None)
