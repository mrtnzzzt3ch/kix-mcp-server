"""Operator opt-in because upstream metadata reads may migrate legacy storage."""

from pydantic_settings import SettingsConfigDict

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.context_config import ContextSettings


class AttachmentPolicy(ContextSettings):
    model_config = SettingsConfigDict(
        env_prefix="KIX_ATTACHMENTS_",
        env_file=".env",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
    enabled: bool = False


def check_enabled() -> None:
    if not AttachmentPolicy().enabled:
        raise KixError(
            "Attachment access is disabled locally; operator legacy-storage review required."
        )
