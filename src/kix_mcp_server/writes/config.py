"""Lazy opt-in configuration, separate from reader and seed credentials."""

from typing import Annotated

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from kix_mcp_server.config import KixSettings
from kix_mcp_server.context_config import ContextSettings

CONFIG = SettingsConfigDict(
    env_prefix="KIX_WRITE_",
    env_file=".env.write",
    extra="ignore",
    frozen=True,
    hide_input_in_errors=True,
)
PositiveID = Annotated[int, Field(strict=True, gt=0)]


class WriteSwitch(ContextSettings):
    model_config = CONFIG
    enabled: bool = False


class WriteSettings(KixSettings):
    model_config = CONFIG
    notes_enabled: bool = False
    state_change_enabled: bool = False
    allowed_target_state_ids: tuple[PositiveID, ...] = Field(default=(), max_length=100)
    note_channel_id: int = Field(gt=0)
    agent_sender_type_id: int = Field(gt=0)
    allowed_queue_ids: tuple[PositiveID, ...] = Field(min_length=1, max_length=100)
    allowed_state_ids: tuple[PositiveID, ...] = Field(min_length=1, max_length=100)
    allowed_priority_ids: tuple[PositiveID, ...] = Field(min_length=1, max_length=100)
    allowed_type_ids: tuple[PositiveID, ...] = Field(min_length=1, max_length=100)
