"""Small CMDB projections and allowlisted search; no class-specific raw data."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AssetSummary(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)

    asset_id: int = Field(validation_alias="ConfigItemID", gt=0)
    asset_number: str = Field(validation_alias="Number", max_length=256)
    name: str = Field(validation_alias="Name", max_length=4096)
    class_id: int = Field(validation_alias="ClassID", gt=0)
    class_name: str | None = Field(default=None, validation_alias="Class", max_length=1024)
    deployment_state_id: int | None = Field(default=None, validation_alias="CurDeplStateID", ge=0)
    deployment_state_name: str | None = Field(
        default=None, validation_alias="CurDeplState", max_length=1024
    )
    incident_state_id: int | None = Field(default=None, validation_alias="CurInciStateID", ge=0)
    incident_state_name: str | None = Field(
        default=None, validation_alias="CurInciState", max_length=1024
    )


class AssetDetails(AssetSummary):
    last_version_id: int | None = Field(default=None, validation_alias="LastVersionID", ge=0)
    created_at: str | None = Field(default=None, validation_alias="CreateTime", max_length=128)
    changed_at: str | None = Field(default=None, validation_alias="ChangeTime", max_length=128)


class AssetCollection(BaseModel):
    assets: list[AssetSummary] = Field(validation_alias="ConfigItem", max_length=100)


class AssetPage(BaseModel):
    assets: list[AssetSummary]
    count: int
    limit: int
    offset: int


class AssetSearch(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)

    query: str | None = Field(default=None, max_length=200)
    asset_number: str | None = Field(default=None, max_length=256)
    class_id: int | None = Field(default=None, gt=0)
    deployment_state_id: int | None = Field(default=None, gt=0)
    incident_state_id: int | None = Field(default=None, gt=0)
    limit: int = Field(default=10, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @field_validator("query", "asset_number")
    @classmethod
    def printable_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value or not value.isprintable():
            raise ValueError("Expected non-empty printable search text")
        return value

    @model_validator(mode="after")
    def condition_required(self) -> Self:
        if all(
            getattr(self, key) is None
            for key in (
                "query",
                "asset_number",
                "class_id",
                "deployment_state_id",
                "incident_state_id",
            )
        ):
            raise ValueError("At least one asset search condition is required")
        return self

    def to_search(self) -> dict:
        search = {}
        if self.query is not None:
            search["OR"] = [
                {"Field": field, "Operator": "CONTAINS", "Value": self.query}
                for field in ("Name", "Number")
            ]
        conditions = []
        if self.asset_number is not None:
            conditions.append({"Field": "Number", "Operator": "EQ", "Value": self.asset_number})
        for key, field in (
            ("class_id", "ClassID"),
            ("deployment_state_id", "DeplStateID"),
            ("incident_state_id", "InciStateID"),
        ):
            value = getattr(self, key)
            if value is not None:
                conditions.append(
                    {"Field": field, "Operator": "EQ", "Type": "NUMERIC", "Value": value}
                )
        if conditions:
            search["AND"] = conditions
        return {"ConfigItem": search}
