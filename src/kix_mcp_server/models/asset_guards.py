"""Source-neutral writer snapshot guard and bounded selected asset paths."""

from typing import Annotated

from pydantic import Field, HttpUrl, field_validator

from kix_mcp_server.config import KixSettings
from kix_mcp_server.models.asset_schema import PATH
from kix_mcp_server.models.base import StrictModel

Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
AssetPath = Annotated[str, Field(min_length=1, max_length=256)]


def selected_paths(value):
    if len(set(value.values())) != len(value) or any(not PATH.fullmatch(p) for p in value.values()):
        raise ValueError("Invalid or duplicate asset field paths")
    return value


class AssetPreparationGuard(StrictModel):
    target_url: HttpUrl
    writer_login: str = Field(min_length=1, max_length=256)
    asset_id: int = Field(gt=0)
    asset_number: str = Field(min_length=1, max_length=256)
    class_id: int = Field(gt=0)
    version_id: int = Field(gt=0)
    definition_id: int = Field(gt=0)
    schema_sha256: Digest
    state_sha256: Digest
    data_sha256: Digest
    _url = field_validator("target_url")(KixSettings.validate_base_url)
    _login = field_validator("writer_login")(KixSettings.validate_username)
