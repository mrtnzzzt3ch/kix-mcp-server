"""Bounded asset-to-asset reference attributes (KIX type CIClassReference)."""

import re
from typing import Annotated, Literal

from pydantic import Field, field_validator

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.base import StrictModel

AssetID = Annotated[int, Field(strict=True, gt=0, le=9999999999)]


class AssetReferenceError(KixError):
    """Controlled invalid/disallowed asset reference, not an HTTP/auth/data failure."""


def _unique(values):
    if len(set(values)) != len(values):
        raise ValueError("Duplicate IDs")
    return values


class AssetSelection(StrictModel):
    asset_id: AssetID


class AssetSelections(StrictModel):
    """Complete new value of a multi-valued asset reference field (CountMax > 1), in order."""

    asset_ids: list[AssetID] = Field(min_length=1, max_length=25)
    _ids = field_validator("asset_ids")(_unique)


class ReferenceFieldPolicy(StrictModel):
    """Allowed classes of referenced assets; targets themselves are read before each write."""

    class_ids: list[AssetID] = Field(min_length=1, max_length=20)
    _ids = field_validator("class_ids")(_unique)


class AssetRef(StrictModel):
    asset_id: AssetID
    class_id: AssetID
    class_name: str | None = Field(default=None, max_length=1024)
    number: str = Field(max_length=256)
    name: str = Field(max_length=4096)


class ReferenceDisplay(StrictModel):
    asset_id: AssetID | None = None
    class_name: str | None = None
    number: str | None = None
    name: str | None = None
    status: Literal["available", "invalid", "unavailable", "missing"]


class AutomaticLink(StrictModel):
    """Link that KIX itself maintains for this field, as named by the class definition."""

    link_type: str | None = Field(default=None, max_length=256)
    direction: Literal["to_reference", "from_reference"]


class ReferenceGuard(StrictModel):
    policy_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    after: dict[str, list[AssetRef]] = Field(min_length=1, max_length=20)
    before: dict[str, list[ReferenceDisplay]] = Field(default_factory=dict, max_length=20)
    automatic_links: dict[str, AutomaticLink] = Field(max_length=20)


def reference_id(value):
    if type(value) is int and 0 < value <= 9999999999:
        return value
    if type(value) is str and re.fullmatch(r"[1-9][0-9]{0,9}", value, re.ASCII):
        return int(value)
    raise AssetReferenceError("Asset reference requires a canonical positive asset ID.")


def reference_ids(value):
    """Normalize a stored single or multi reference value to a list of IDs ([] when empty)."""
    if value in (None, "", []):
        return []
    values = value if isinstance(value, list) else [value]
    return [reference_id(item) for item in values]


def reference_display(ref):
    return ReferenceDisplay(
        asset_id=ref.asset_id,
        class_name=ref.class_name,
        number=ref.number,
        name=ref.name,
        status="available",
    )
