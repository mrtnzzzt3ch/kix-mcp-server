"""Neutral bounded contact-write bindings (D2b step 1): IDs and validity only, no names."""

import re
from typing import Annotated, Literal

from pydantic import Field, field_validator

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.base import StrictModel

ContactID = Annotated[int, Field(strict=True, gt=0, le=9999999999)]


class ContactError(KixError):
    """Controlled invalid/disallowed contact reference, not an HTTP/auth/data failure."""


class ContactSelection(StrictModel):
    contact_id: ContactID


class ContactSelections(StrictModel):
    """Complete new value of a multi-valued Contact field (CountMax > 1), in order."""

    contact_ids: list[ContactID] = Field(min_length=1, max_length=25)

    @field_validator("contact_ids")
    @classmethod
    def unique_ids(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate contact IDs")
        return values


class ContactFieldPolicy(StrictModel):
    contact_ids: list[ContactID] = Field(min_length=1, max_length=100)

    @field_validator("contact_ids")
    @classmethod
    def unique_ids(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate contact IDs")
        return values


class ContactRef(StrictModel):
    contact_id: ContactID
    valid_id: int | None = Field(ge=0)


class ContactDisplay(StrictModel):
    contact_id: ContactID | None = None
    valid_id: int | None = None
    status: Literal["available", "invalid", "unavailable", "missing"]


class ContactGuard(StrictModel):
    policy_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    after: dict[str, list[ContactRef]] = Field(min_length=1, max_length=20)
    before: dict[str, list[ContactDisplay]] = Field(default_factory=dict, max_length=20)


def contact_ids(value):
    """Normalize a stored single or multi Contact value to a list of IDs ([] when empty)."""
    if value in (None, "", []):
        return []
    values = value if isinstance(value, list) else [value]
    return [contact_id(item) for item in values]


def contact_id(value):
    if type(value) is int and 0 < value <= 9999999999:
        return value
    if type(value) is str and re.fullmatch(r"[1-9][0-9]{0,9}", value, re.ASCII):
        return int(value)
    raise ContactError("Contact reference requires a canonical positive contact ID.")


def contact_valid(ref):
    """Conservative: backend compares the Valid name with 'valid'; only ValidID 1 is assumed."""
    return ref.valid_id == 1


def contact_display(ref):
    return ContactDisplay(
        contact_id=ref.contact_id,
        valid_id=ref.valid_id,
        status="available" if contact_valid(ref) else "invalid",
    )
