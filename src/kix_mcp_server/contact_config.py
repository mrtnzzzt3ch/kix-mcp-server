"""Lazy local opt-in for the explicitly requested contact email projection."""

from pydantic_settings import SettingsConfigDict

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.context_config import ContextSettings


class ContactPolicy(ContextSettings):
    model_config = SettingsConfigDict(
        env_prefix="KIX_CONTACT_",
        env_file=".env",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
    email_enabled: bool = False


def check_email(include_email: bool) -> None:
    if type(include_email) is not bool:
        raise KixError("Expected a boolean contact email opt-in.")
    if include_email and not ContactPolicy().email_enabled:
        raise KixError("Contact email access is disabled locally.")
