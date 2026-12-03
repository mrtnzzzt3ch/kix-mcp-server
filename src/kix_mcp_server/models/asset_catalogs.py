"""Minimal CMDB metadata projections; names remain untrusted data."""

from pydantic import BaseModel, ConfigDict, Field


class AssetCatalogEntry(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    id: int = Field(validation_alias="ID", gt=0)
    name: str | None = Field(default=None, validation_alias="Name", max_length=1024)
    valid_id: int | None = Field(default=None, validation_alias="ValidID", ge=0)


class AssetCatalogPage(BaseModel):
    entries: list[AssetCatalogEntry]
    count: int
    limit: int
    offset: int
