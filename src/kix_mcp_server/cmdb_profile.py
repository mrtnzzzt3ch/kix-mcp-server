"""Shared, credential-free CMDB policy and its independent projections."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, TypeAdapter, field_validator, model_validator

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.asset_config import AssetWriteSwitch
from kix_mcp_server.config import KixSettings
from kix_mcp_server.context import ContextConfigurationError
from kix_mcp_server.local_files import read_private
from kix_mcp_server.models.asset_choices import ChoiceFieldPolicy, catalog_name
from kix_mcp_server.models.asset_schema import PATH, fingerprint
from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.workbench import AssetPolicy as WriterAssetPolicy

IDs = Annotated[tuple[Annotated[int, Field(gt=0)], ...], Field(max_length=100)]


class NativeAssetCredentials(KixSettings):
    model_config = AssetWriteSwitch.model_config


class FieldPolicy(StrictModel):
    read: bool = False
    identify: bool = False
    write: bool = False
    catalog: str | None = None
    list_choices: bool = False
    item_ids: IDs = ()

    @model_validator(mode="after")
    def check_roles(self):
        if not (self.read or self.identify or self.write or self.list_choices):
            raise ValueError("Field requires an explicit permission")
        if self.catalog is None:
            if self.list_choices or self.item_ids:
                raise ValueError("Choice permissions require a catalog")
        else:
            catalog_name(self.catalog)
            if self.identify or self.write != bool(self.item_ids):
                raise ValueError("Catalog writes require explicit item IDs")
            if self.read and not self.list_choices:
                raise ValueError("Reading a catalog value requires an explicit catalog binding")
            if self.item_ids:
                ChoiceFieldPolicy(catalog_class=self.catalog, item_ids=list(self.item_ids))
        return self


class ClassPolicy(StrictModel):
    schema_allowed: bool = Field(default=False, alias="schema")
    fields: dict[str, FieldPolicy] = Field(default_factory=dict, max_length=20)

    @field_validator("fields")
    @classmethod
    def check_paths(cls, fields):
        if any(not PATH.fullmatch(path) for path in fields):
            raise ValueError("Invalid asset field path")
        return fields


class CMDBProfile(StrictModel):
    schema_version: Literal[1]
    base_url: HttpUrl
    discovery: bool = False
    classes: dict[Annotated[str, Field(pattern=r"^[1-9][0-9]{0,9}$")], ClassPolicy] = Field(
        default_factory=dict, max_length=10
    )
    deployment_state_ids: IDs = ()
    incident_state_ids: IDs = ()

    _url = field_validator("base_url")(KixSettings.validate_base_url)

    @field_validator("deployment_state_ids", "incident_state_ids")
    @classmethod
    def unique_ids(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate status IDs")
        return values

    def _select(self, permission):
        return {
            key: {
                path: field for path, field in policy.fields.items() if getattr(field, permission)
            }
            for key, policy in self.classes.items()
            if any(getattr(field, permission) for field in policy.fields.values())
        }

    def reader(self):
        return {
            "discovery_enabled": self.discovery,
            "schema_class_ids": tuple(
                int(key) for key, p in self.classes.items() if p.schema_allowed
            ),
            "fields": {key: tuple(fields) for key, fields in self._select("read").items()},
            "identity_fields": {
                key: tuple(fields) for key, fields in self._select("identify").items()
            },
            "choice_fields": {
                key: {path: field.catalog for path, field in fields.items()}
                for key, fields in self._select("list_choices").items()
            },
            # Profiles have no Contact reference permission; keep D2a disabled here.
            "contact_fields": {},
        }

    def writer(self):
        writable = self._select("write")
        return {
            "asset_fields": {key: tuple(fields) for key, fields in writable.items()},
            "asset_choice_fields": {
                key: {
                    path: ChoiceFieldPolicy(
                        catalog_class=field.catalog, item_ids=list(field.item_ids)
                    )
                    for path, field in fields.items()
                    if field.catalog is not None
                }
                for key, fields in writable.items()
                if any(field.catalog is not None for field in fields.values())
            },
            "asset_deployment_state_ids": self.deployment_state_ids,
            "asset_incident_state_ids": self.incident_state_ids,
        }

    @field_validator("schema_version", mode="before")
    @classmethod
    def integer_version(cls, value):
        if type(value) is not int:
            raise ValueError("Schema version must be an integer")
        return value

    def writer_digest(self):
        writer = self.writer()
        return fingerprint(
            [
                str(self.base_url).rstrip("/"),
                WriterAssetPolicy(
                    fields=writer["asset_fields"],
                    choice_fields=writer["asset_choice_fields"],
                    deployment_state_ids=self.deployment_state_ids,
                    incident_state_ids=self.incident_state_ids,
                ).model_dump(mode="json"),
            ]
        )

    def check_target(self, url):
        try:
            target = KixSettings.validate_base_url(TypeAdapter(HttpUrl).validate_python(url))
        except ValueError:
            raise ContextConfigurationError("Invalid connection target for CMDB profile.") from None
        if str(self.base_url).rstrip("/") != str(target).rstrip("/"):
            raise ContextConfigurationError("CMDB profile target differs from the KIX connection.")


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def load_cmdb_profile(path: Path) -> CMDBProfile:
    try:
        if not path.is_absolute():
            raise ValueError("Relative profile path")
        raw = read_private(path)
        json.loads(raw, object_pairs_hook=_unique_pairs)
        return CMDBProfile.model_validate_json(raw)
    except (ValueError, OSError, RecursionError, KixError):
        raise ContextConfigurationError(
            "Invalid CMDB profile: check private file access, format and permissions."
        ) from None
