"""Neutral bounded catalog bindings; labels are data, never inferred identifiers."""

import re
from typing import Annotated, Literal

from pydantic import Field, field_validator

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.base import StrictModel

ChoiceID = Annotated[int, Field(strict=True, gt=0, le=9999999999)]


def catalog_name(value: str) -> str:
    if (
        type(value) is not str
        or value in ("", "0")
        or len(value) > 256
        or value != value.strip()
        or not value.isprintable()
    ):
        raise ValueError("Invalid catalog class")
    return value


class CatalogSelection(StrictModel):
    catalog_item_id: ChoiceID


class ChoiceFieldPolicy(StrictModel):
    catalog_class: str
    item_ids: list[ChoiceID] = Field(min_length=1, max_length=100)
    _class = field_validator("catalog_class")(catalog_name)

    @field_validator("item_ids")
    @classmethod
    def unique_ids(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate catalog item IDs")
        return values


class ChoiceItem(StrictModel):
    item_id: ChoiceID
    catalog_class: str
    name: str = Field(max_length=1024)
    valid_id: int = Field(ge=0)


class ChoiceDisplay(StrictModel):
    item_id: ChoiceID | None = None
    name: str | None = Field(default=None, max_length=1024)
    valid_id: int | None = None
    status: Literal["available", "invalid", "unavailable", "missing"]


class ChoiceGuard(StrictModel):
    policy_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    after: dict[str, ChoiceItem] = Field(min_length=1, max_length=20)
    before: dict[str, ChoiceDisplay] = Field(default_factory=dict, max_length=20)


class ChoicePage(StrictModel):
    class_id: int
    field_path: str
    catalog_class: str
    entries: list[ChoiceItem]
    count: int
    limit: int
    offset: int


class ChoiceError(KixError):
    """Controlled invalid/disallowed selection, not an HTTP/auth/data failure."""


def choice_id(value):
    if type(value) is int and 0 < value <= 9999999999:
        return value
    if type(value) is str and re.fullmatch(r"[1-9][0-9]{0,9}", value):
        return int(value)
    raise ChoiceError("Catalog selection requires a canonical positive item ID.")


def choice_valid(item):
    return item.valid_id == 1 and item.name not in ("", "0")


def display(item):
    return ChoiceDisplay(
        item_id=item.item_id,
        name=item.name,
        valid_id=item.valid_id,
        status="available" if choice_valid(item) else "invalid",
    )
