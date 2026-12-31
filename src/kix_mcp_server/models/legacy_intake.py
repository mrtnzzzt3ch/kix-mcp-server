"""Frozen source and evidence models, only to read plans saved by versions 0.22 and 0.23."""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator


def offset_time(value: str) -> str:
    if datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is None:
        raise ValueError("Timestamp requires an offset")
    return value


Timestamp = Annotated[str, Field(max_length=40), AfterValidator(offset_time)]
Reference = Annotated[
    str,
    Field(
        min_length=1,
        max_length=2048,
        pattern=r"^[^\s\x00-\x1f\x7f](?:[^\x00-\x1f\x7f]*[^\s\x00-\x1f\x7f])?$",
    ),
]
Identifier = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9._-]{0,63}$")]
FactKey = Literal[
    "name",
    "manufacturer",
    "model",
    "serial_number",
    "fqdn",
    "mac_address",
    "ip_address",
    "operating_system",
    "os_version",
    "firmware_version",
    "purpose",
    "platform",
    "resources",
    "backup",
    "support_end",
    "criticality",
]


class IntakeModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)


class Evidence(IntakeModel):
    kind: Literal["G", "A", "O"]
    reference: Reference | None = None
    observed_at: Timestamp | None = None

    @model_validator(mode="after")
    def attribution(self) -> Self:
        if self.kind == "O":
            if self.reference is not None or self.observed_at is not None:
                raise ValueError("Unknown evidence has no attribution")
        elif self.reference is None or self.observed_at is None:
            raise ValueError("Declared evidence requires reference and time")
        return self


class Source(IntakeModel):
    kind: Literal["audit", "systemanalyse", "kali"]
    reference: Reference
    revision: Reference
    observed_at: Timestamp
    run_status: Literal["complete", "partial", "failed"]


class Subject(IntakeModel):
    namespace: Identifier
    key: Identifier
