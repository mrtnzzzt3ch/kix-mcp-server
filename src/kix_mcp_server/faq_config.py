"""FAQ activation requires an operator check for legacy GET-time number backfilling."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from kix_mcp_server.api.errors import KixError


class FAQPolicy(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="KIX_FAQ_",
        env_file=".env",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
    enabled: bool = False


def check_enabled() -> None:
    if not FAQPolicy().enabled:
        raise KixError("FAQ access is disabled locally; operator legacy-number review required.")
