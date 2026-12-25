"""Explicit local per-class field policies; no guessed IDs or default attribute exposure."""

import re
from typing import Annotated

from pydantic import Field, field_validator, model_validator
from pydantic_settings import SettingsConfigDict

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.context_config import ContextSettings
from kix_mcp_server.models.asset_choices import ChoiceFieldPolicy, catalog_name
from kix_mcp_server.models.asset_contact_writes import ContactFieldPolicy
from kix_mcp_server.models.asset_references import ReferenceFieldPolicy
from kix_mcp_server.models.asset_schema import PATH, write_path


def validate_profiles(
    value: dict[str, tuple[str, ...]], *, valid=PATH.fullmatch
) -> dict[str, tuple[str, ...]]:
    if len(value) > 10 or any(
        not re.fullmatch(r"[1-9][0-9]{0,9}", key)
        or not 1 <= len(paths) <= 20
        or len(set(paths)) != len(paths)
        or any(not valid(path) for path in paths)
        for key, paths in value.items()
    ):
        raise ValueError("Invalid local asset field policy")
    return value


def validate_write_profiles(value: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    """Write policies may additionally name numbered rows of valued groups."""
    return validate_profiles(value, valid=write_path)


class AssetPolicy(ContextSettings):
    cmdb_policy = "reader"
    model_config = SettingsConfigDict(
        env_prefix="KIX_ASSET_",
        env_file=".env",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
    fields: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    _profiles = field_validator("fields")(validate_profiles)

    def paths(self, class_id: int) -> tuple[str, ...]:
        if type(class_id) is not int or class_id < 1 or str(class_id) not in self.fields:
            raise KixError("Asset class details are disabled locally or class is not approved.")
        return self.fields[str(class_id)]


class AssetDiscoveryPolicy(ContextSettings):
    cmdb_policy = "reader"
    model_config = AssetPolicy.model_config
    discovery_enabled: bool = False
    schema_class_ids: tuple[Annotated[int, Field(strict=True, gt=0)], ...] = ()

    @field_validator("schema_class_ids")
    @classmethod
    def bounded_classes(cls, values):
        if len(values) > 100 or len(set(values)) != len(values):
            raise ValueError("Invalid asset schema class allowlist")
        return values


class AssetIdentityPolicy(ContextSettings):
    cmdb_policy = "reader"
    model_config = AssetPolicy.model_config
    identity_fields: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    _profiles = field_validator("identity_fields")(validate_profiles)

    def paths(self, class_id: int) -> tuple[str, ...]:
        if str(class_id) not in self.identity_fields:
            raise KixError("Asset identity lookup is disabled locally for this class.")
        return self.identity_fields[str(class_id)]


def validate_choice_profiles(value):
    validate_profiles({key: tuple(fields) for key, fields in value.items()})
    return value


def validate_write_choice_profiles(value):
    validate_write_profiles({key: tuple(fields) for key, fields in value.items()})
    return value


class AssetChoicePolicy(ContextSettings):
    cmdb_policy = "reader"
    model_config = AssetPolicy.model_config
    choice_fields: dict[str, dict[str, str]] = Field(default_factory=dict)

    @field_validator("choice_fields")
    @classmethod
    def bindings(cls, value):
        validate_choice_profiles(value)
        for fields in value.values():
            for name in fields.values():
                catalog_name(name)
        return value

    def catalog(self, class_id, path):
        try:
            return self.choice_fields[str(class_id)][path]
        except KeyError:
            raise KixError("Asset choice field is not approved locally.") from None


class AssetContactPolicy(ContextSettings):
    """Separate, empty-by-default reader profile for single Contact reference IDs (D2a)."""

    cmdb_policy = "reader"
    model_config = AssetPolicy.model_config
    contact_fields: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    _profiles = field_validator("contact_fields")(validate_profiles)

    def paths(self, class_id: int) -> tuple[str, ...]:
        return self.contact_fields.get(str(class_id), ())


class AssetWriteSwitch(ContextSettings):
    model_config = SettingsConfigDict(
        env_prefix="KIX_WRITE_",
        env_file=".env.write",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
    enabled: bool = False
    asset_create_enabled: bool = False
    asset_update_enabled: bool = False


class AssetWriteSettings(KixSettings):
    cmdb_policy = "writer"
    model_config = AssetWriteSwitch.model_config
    asset_fields: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    asset_choice_fields: dict[str, dict[str, ChoiceFieldPolicy]] = Field(default_factory=dict)
    _choices = field_validator("asset_choice_fields")(validate_write_choice_profiles)
    # D2b: single Contact attributes, explicit contact ID allowlist; path must also be in
    # asset_fields. Empty by default; no name/e-mail lookup and no reader fallback.
    asset_contact_fields: dict[str, dict[str, ContactFieldPolicy]] = Field(default_factory=dict)
    _contacts = field_validator("asset_contact_fields")(validate_write_choice_profiles)
    # Asset references (location, network, software): allowed classes of referenced assets.
    asset_reference_fields: dict[str, dict[str, ReferenceFieldPolicy]] = Field(default_factory=dict)
    _references = field_validator("asset_reference_fields")(validate_write_choice_profiles)
    asset_deployment_state_ids: tuple[Annotated[int, Field(strict=True, gt=0)], ...] = ()
    asset_incident_state_ids: tuple[Annotated[int, Field(strict=True, gt=0)], ...] = ()
    _profiles = field_validator("asset_fields")(validate_write_profiles)

    @field_validator("asset_deployment_state_ids", "asset_incident_state_ids")
    @classmethod
    def positive_ids(cls, values):
        if len(values) > 100:
            raise ValueError("Invalid local asset status allowlist")
        return values

    @model_validator(mode="after")
    def reference_paths_also_writable(self):
        for cls, fields in self.asset_contact_fields.items():
            if not set(fields) <= set(self.asset_fields.get(cls, ())):
                raise ValueError("Contact write paths must also be in KIX_WRITE_ASSET_FIELDS")
        for cls, fields in self.asset_reference_fields.items():
            if not set(fields) <= set(self.asset_fields.get(cls, ())):
                raise ValueError("Reference write paths must also be in KIX_WRITE_ASSET_FIELDS")
        return self

    def paths(self, class_id: int) -> tuple[str, ...]:
        if type(class_id) is not int or str(class_id) not in self.asset_fields:
            raise KixError("Asset write class is not in the local allowlist.")
        return self.asset_fields[str(class_id)]


def check_asset_reader_target(connection, *policies):
    """Check all policy snapshots against the exact connection before authentication."""
    target = str(connection.base_url).rstrip("/")
    if any(p._cmdb_target not in (None, target) for p in policies):
        raise KixError("CMDB profile target differs from the KIX connection.")
    return connection
