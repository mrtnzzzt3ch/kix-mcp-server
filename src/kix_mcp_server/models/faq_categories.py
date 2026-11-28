"""Minimal FAQ category metadata; no locally inferred tree or article expansion."""

from pydantic import BaseModel, ConfigDict, Field


class FAQCategory(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    category_id: int = Field(validation_alias="ID", gt=0)
    name: str | None = Field(default=None, validation_alias="Name", max_length=1024)
    fullname: str | None = Field(default=None, validation_alias="Fullname", max_length=4096)
    parent_id: int | None = Field(default=None, validation_alias="ParentID", ge=0)
    valid_id: int | None = Field(default=None, validation_alias="ValidID", ge=0)


class FAQCategoryPage(BaseModel):
    categories: list[FAQCategory]
    count: int
    limit: int
    offset: int
