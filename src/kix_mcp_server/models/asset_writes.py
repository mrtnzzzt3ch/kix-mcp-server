"""Private asset plans; public previews deliberately exclude unselected preserved values."""

from typing import Literal

from pydantic import Field, HttpUrl, JsonValue, field_validator

from kix_mcp_server.models.seed import SeedModel


class AssetVersionPayload(SeedModel):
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


class AssetProposal(SeedModel):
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


class AssetReceipt(SeedModel):
    operation: Literal["create_asset", "update_asset"]
    plan_id: str
    asset_id: int = Field(gt=0)
    asset_number: str = Field(max_length=256)
    version_id: int = Field(gt=0)
    replayed: bool = False


class StoredAssetPlan(SeedModel):
    proposal: AssetProposal
    status: Literal["planned", "pending", "confirmed"] = "planned"
    asset_id: int | None = Field(default=None, gt=0)
    receipt: AssetReceipt | None = None
    receipt_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
