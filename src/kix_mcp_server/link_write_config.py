"""Separate, disabled-by-default writer settings for single Link create/remove plans (F1)."""

from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import SettingsConfigDict

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.context_config import ContextSettings

LinkPair = Literal["Ticket-ConfigItem", "ConfigItem-Ticket", "ConfigItem-ConfigItem"]
TypeName = Annotated[str, Field(min_length=1, max_length=256)]

CONFIG = SettingsConfigDict(
    env_prefix="KIX_WRITE_",
    env_file=".env.write",
    extra="ignore",
    frozen=True,
    hide_input_in_errors=True,
)


class LinkWriteSwitch(ContextSettings):
    model_config = CONFIG
    enabled: bool = False
    links_enabled: bool = False


class LinkWriteSettings(KixSettings):
    model_config = CONFIG
    link_types: dict[LinkPair, tuple[TypeName, ...]] = Field(default_factory=dict)

    @field_validator("link_types")
    @classmethod
    def printable_types(cls, value):
        for names in value.values():
            if not names or len(names) > 20 or len(set(names)) != len(names):
                raise ValueError("Expected 1..20 distinct link type names per pair")
            for name in names:
                if name != name.strip() or not name.isprintable():
                    raise ValueError("Expected printable link type names")
        return value

    def require_type(self, source_object: str, target_object: str, link_type: str) -> None:
        pair = f"{source_object}-{target_object}"
        if link_type not in self.link_types.get(pair, ()):
            raise KixError("Link pair or type is not in the local allowlist.")
