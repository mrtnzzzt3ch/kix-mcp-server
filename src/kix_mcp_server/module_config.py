"""Local process-only capability selection, independent of KIX credentials and .env."""

import json
import os

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from kix_mcp_server.modules import DEFAULT_MODULES, ModuleName


class ModuleConfigurationError(ValueError):
    """Redacted startup failure; never include the supplied environment value."""


class ModuleSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)
    modules: tuple[ModuleName, ...] = Field(default=DEFAULT_MODULES, max_length=15)

    @field_validator("modules")
    @classmethod
    def unique(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Duplicate module names")
        return value


def selected_modules(explicit: tuple[ModuleName, ...] | None = None) -> tuple[ModuleName, ...]:
    try:
        if explicit is not None:
            return ModuleSettings(modules=explicit).modules
        raw = os.environ.get("KIX_MCP_MODULES")
        if raw is None:
            return ModuleSettings().modules
        return ModuleSettings(modules=json.loads(raw)).modules
    except (ValidationError, ValueError, RecursionError):
        raise ModuleConfigurationError(
            "Invalid KIX_MCP_MODULES: use a JSON list of unique supported module names."
        ) from None
