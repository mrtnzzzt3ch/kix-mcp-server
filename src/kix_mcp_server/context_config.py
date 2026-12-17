"""Isolated reader file source; legacy mode retains its existing Settings semantics."""

import os
from io import StringIO
from pathlib import Path
from typing import ClassVar

from dotenv.parser import parse_stream
from pydantic import BaseModel, PrivateAttr
from pydantic_settings import BaseSettings, EnvSettingsSource

from kix_mcp_server.context import ContextConfigurationError, get_context, validate_directory

READER_KEYS = frozenset(
    {
        "KIX_BASE_URL",
        "KIX_USERNAME",
        "KIX_PASSWORD",
        "KIX_TIMEOUT",
        "KIX_ASSET_FIELDS",
        "KIX_ASSET_CHOICE_FIELDS",
        "KIX_ASSET_CONTACT_FIELDS",
        "KIX_ASSET_IDENTITY_FIELDS",
        "KIX_ASSET_DISCOVERY_ENABLED",
        "KIX_ASSET_SCHEMA_CLASS_IDS",
        "KIX_CONTACT_EMAIL_ENABLED",
    }
)
READER_PREFIXES = ("KIX_", "KIX_ASSET_", "KIX_CONTACT_")


def reader_values(context) -> dict[str, str]:
    if context.reader is not None:
        return dict(context.reader)
    # Lazy imports preserve credential/API-free server composition and local diagnostics.
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.local_files import read_private

    try:
        validate_directory(context.directory)
        raw = read_private(context.directory / "reader.env").decode("utf-8")
        values = {}
        for binding in parse_stream(StringIO(raw)):
            if binding.error:
                raise ValueError("Malformed dotenv")
            if binding.key is None:
                continue
            key = binding.key.upper()
            if key not in READER_KEYS or key.lower() in values or binding.value is None:
                raise ValueError("Unknown, duplicate or incomplete key")
            values[key.lower()] = binding.value
        return values
    except (KixError, OSError, ValueError):
        raise ContextConfigurationError(
            "Invalid, missing or non-private research reader configuration."
        ) from None


class ReaderFileSource(EnvSettingsSource):
    def __init__(self, settings_cls, values):
        self.values = values
        super().__init__(settings_cls, case_sensitive=False)

    def _load_env_vars(self):
        return self.values


class ContextSettings(BaseSettings):
    cmdb_policy: ClassVar[str | None] = None
    _cmdb_target: str | None = PrivateAttr(default=None)
    _cmdb_digest: str | None = PrivateAttr(default=None)

    def __init__(self, **values):
        from kix_mcp_server import workbench_config

        reader_in_combined = (
            workbench_config._active is not None
            and workbench_config._active.allow_desktop_reader
            and self.model_config.get("env_prefix") in READER_PREFIXES
        )
        if workbench_config._active is not None and not reader_in_combined:
            if values:
                raise ContextConfigurationError("Workbench settings cannot be overridden locally.")
            BaseModel.__init__(self, **workbench_config.settings_values(type(self)))
            return
        context = get_context()
        if context is None:
            self._init_native(values)
            return
        prefix = self.model_config.get("env_prefix")
        if prefix not in READER_PREFIXES:
            from kix_mcp_server.api.errors import KixError

            raise KixError("This operation is disabled in research context mode.")
        if values:
            raise ContextConfigurationError("Reader context settings cannot be overridden locally.")
        try:
            data = ReaderFileSource(type(self), reader_values(context))()
            # Never instantiate default env/dotenv/secrets sources in this mode.
            BaseModel.__init__(self, **data)
            if self.cmdb_policy == "reader" and context.cmdb_source is not None:
                from kix_mcp_server.cmdb_profile import load_cmdb_profile

                source = load_cmdb_profile(context.cmdb_source)
                source.check_target(dict(context.reader)["kix_base_url"])
                policy = source.reader()
                if self.model_dump() != {key: policy[key] for key in data}:
                    raise ContextConfigurationError(
                        "CMDB reader profile changed; restart required."
                    )
        except (ValueError, RecursionError):
            raise ContextConfigurationError(
                "Invalid private research reader configuration."
            ) from None

    def _init_native(self, values):
        selected = os.environ.get("KIX_CMDB_PROFILE") if self.cmdb_policy else None
        if selected is None:
            super().__init__(**values)
            return

        from kix_mcp_server.cmdb_profile import NativeAssetCredentials, load_cmdb_profile
        from kix_mcp_server.config import KixSettings

        profile = load_cmdb_profile(Path(selected))
        try:
            if self.cmdb_policy == "writer":
                credentials = NativeAssetCredentials(**values)
                profile.check_target(credentials.base_url)
                BaseModel.__init__(self, **(credentials.model_dump() | profile.writer()))
                self._cmdb_digest = profile.writer_digest()
            else:
                reader = KixSettings()
                profile.check_target(reader.base_url)
                fields = profile.reader()
                BaseModel.__init__(self, **{key: fields[key] for key in type(self).model_fields})
                self._cmdb_target = str(profile.base_url).rstrip("/")
        except ValueError as exc:
            if isinstance(exc, ContextConfigurationError):
                raise
            raise ContextConfigurationError("Invalid local CMDB profile configuration.") from None
