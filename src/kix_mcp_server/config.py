"""Separate local server settings and lazy, validated KIX configuration."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, field_validator
from pydantic_settings import SettingsConfigDict

from kix_mcp_server.context_config import ContextSettings


class Settings(BaseModel):
    """Only STDIO is supported; these settings never load credentials."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: Literal["kix-mcp-server"] = "kix-mcp-server"
    transport: Literal["stdio"] = "stdio"


class KixSettings(ContextSettings):
    """Loaded only on a KIX tool call; .env is relative to the working directory."""

    model_config = SettingsConfigDict(
        env_prefix="KIX_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    base_url: HttpUrl
    username: str = Field(min_length=1, max_length=256, repr=False)
    password: SecretStr = Field(min_length=1)
    timeout: float = Field(default=15, ge=1, le=60, allow_inf_nan=False)

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: HttpUrl) -> HttpUrl:
        if (
            value.scheme != "https"
            or value.username is not None
            or value.password is not None
            or value.query is not None
            or value.fragment is not None
            or value.path not in ("/api/v1", "/api/v1/")
        ):
            raise ValueError("Expected an HTTPS API URL ending in /api/v1 without credentials")
        return value

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not value.strip() or value != value.strip() or any(c in value for c in "\r\n"):
            raise ValueError("Expected a non-empty login name without surrounding whitespace")
        return value
