"""Credential-free operator profiles with the same existing write policy boundaries."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, field_validator, model_validator

from kix_mcp_server.asset_config import validate_write_choice_profiles, validate_write_profiles
from kix_mcp_server.config import KixSettings
from kix_mcp_server.link_write_config import LinkPair, TypeName, check_link_types
from kix_mcp_server.models.asset_choices import ChoiceFieldPolicy
from kix_mcp_server.models.asset_contact_writes import ContactFieldPolicy
from kix_mcp_server.models.asset_references import ReferenceFieldPolicy
from kix_mcp_server.models.base import StrictModel

Operation = Literal[
    "create_ticket",
    "add_note",
    "set_state",
    "set_fields",
    "create_asset",
    "update_asset",
    "create_link",
    "remove_link",
]
ID = Annotated[int, Field(gt=0)]
IDs = Annotated[tuple[ID, ...], Field(max_length=100)]


class TicketPolicy(StrictModel):
    note_channel_id: ID | None = None
    agent_sender_type_id: ID | None = None
    allowed_queue_ids: IDs = ()
    allowed_state_ids: IDs = ()
    allowed_priority_ids: IDs = ()
    allowed_type_ids: IDs = ()
    allowed_target_state_ids: IDs = ()
    # Ticket field changes: omitted while empty so stored profiles keep their digests.
    allowed_target_queue_ids: IDs = Field(default=(), exclude_if=lambda value: not value)
    allowed_target_priority_ids: IDs = Field(default=(), exclude_if=lambda value: not value)
    allowed_target_type_ids: IDs = Field(default=(), exclude_if=lambda value: not value)
    allowed_target_owner_ids: IDs = Field(default=(), exclude_if=lambda value: not value)
    allowed_target_responsible_ids: IDs = Field(default=(), exclude_if=lambda value: not value)

    def field_targets(self) -> dict[str, tuple[int, ...]]:
        return {
            f"allowed_target_{name}_ids": getattr(self, f"allowed_target_{name}_ids")
            for name in ("queue", "priority", "type", "owner", "responsible")
        }


class AssetPolicy(StrictModel):
    choice_fields: dict[str, dict[str, ChoiceFieldPolicy]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    _choices = field_validator("choice_fields")(validate_write_choice_profiles)
    # D2b: omitted while empty so stored profiles and plan bindings keep their digests.
    contact_fields: dict[str, dict[str, ContactFieldPolicy]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    _contacts = field_validator("contact_fields")(validate_write_choice_profiles)
    reference_fields: dict[str, dict[str, ReferenceFieldPolicy]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    _references = field_validator("reference_fields")(validate_write_choice_profiles)
    fields: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    deployment_state_ids: IDs = ()
    incident_state_ids: IDs = ()
    _fields = field_validator("fields")(validate_write_profiles)

    @model_validator(mode="after")
    def reference_paths_also_writable(self):
        for cls, fields in self.contact_fields.items():
            if not set(fields) <= set(self.fields.get(cls, ())):
                raise ValueError("Contact write paths must also be asset write fields")
        for cls, fields in self.reference_fields.items():
            if not set(fields) <= set(self.fields.get(cls, ())):
                raise ValueError("Reference write paths must also be asset write fields")
        return self


class LinkPolicy(StrictModel):
    link_types: dict[LinkPair, tuple[TypeName, ...]] = Field(default_factory=dict)
    _types = field_validator("link_types")(check_link_types)


class WorkbenchProfile(StrictModel):
    schema_version: Literal[1]
    context_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    base_url: HttpUrl
    writer_login: str = Field(min_length=1, max_length=256)
    operations: tuple[Operation, ...] = Field(default=(), max_length=8)
    ticket: TicketPolicy = Field(default_factory=TicketPolicy)
    asset: AssetPolicy = Field(default_factory=AssetPolicy)
    link: LinkPolicy = Field(
        default_factory=LinkPolicy, exclude_if=lambda value: not value.link_types
    )
    cmdb_profile_path: str | None = Field(default=None, exclude_if=lambda value: value is None)

    @field_validator("cmdb_profile_path")
    @classmethod
    def absolute_profile_path(cls, value):
        if value is not None and not Path(value).is_absolute():
            raise ValueError("CMDB profile path must be absolute")
        return value

    @field_validator("base_url")
    @classmethod
    def url(cls, value):
        return KixSettings.validate_base_url(value)

    @field_validator("writer_login")
    @classmethod
    def login(cls, value):
        return KixSettings.validate_username(value)

    @model_validator(mode="after")
    def active_policies(self):
        if self.cmdb_profile_path is not None and self.asset.contact_fields:
            raise ValueError("CMDB profile snapshots carry no contact write policy")
        if self.cmdb_profile_path is not None and self.asset.reference_fields:
            raise ValueError("CMDB profile snapshots carry no reference write policy")
        if len(set(self.operations)) != len(self.operations):
            raise ValueError("Duplicate operations")
        if set(self.operations) & {"create_ticket", "add_note", "set_state", "set_fields"}:
            t = self.ticket
            if not all(
                (
                    t.note_channel_id,
                    t.agent_sender_type_id,
                    t.allowed_queue_ids,
                    t.allowed_state_ids,
                    t.allowed_priority_ids,
                    t.allowed_type_ids,
                )
            ):
                raise ValueError("Complete verified ticket policy required")
        if "set_state" in self.operations and not self.ticket.allowed_target_state_ids:
            raise ValueError("Target states required")
        if "set_fields" in self.operations and not any(self.ticket.field_targets().values()):
            raise ValueError("At least one field target list required")
        if set(self.operations) & {"create_asset", "update_asset"}:
            if not all(
                (self.asset.fields, self.asset.deployment_state_ids, self.asset.incident_state_ids)
            ):
                raise ValueError("Complete verified asset policy required")
        if set(self.operations) & {"create_link", "remove_link"} and not self.link.link_types:
            raise ValueError("Allowed link types required")
        return self
