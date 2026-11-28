"""Writer-only credentials, loaded only by explicit CLI Apply."""

from pydantic_settings import SettingsConfigDict

from kix_mcp_server.config import KixSettings


class SeedSettings(KixSettings):
    model_config = SettingsConfigDict(
        env_prefix="KIX_SEED_",
        env_file=".env.seed",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )
