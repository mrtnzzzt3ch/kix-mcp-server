"""Process-bound technical context selection; only directory metadata, never credentials."""

import os
import re
import stat
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


class ContextConfigurationError(ValueError):
    """Static, redacted context/configuration error."""


@dataclass(frozen=True)
class ResearchContext:
    context_id: str
    directory: Path | None
    reader: tuple[tuple[str, str], ...] | None = field(default=None, repr=False)
    cmdb_source: Path | None = field(default=None, repr=False)


_desktop_context: ResearchContext | None = None


def bind_desktop_reader(
    context_id: str, values: tuple[tuple[str, str], ...], *, cmdb_source: Path | None = None
) -> None:
    """Internal startup binding; never replace any previously selected context."""
    global _desktop_context
    if _desktop_context is not None or get_context.cache_info().currsize:
        raise ContextConfigurationError("Research context is already bound to this process.")
    _desktop_context = ResearchContext(
        context_id=context_id, directory=None, reader=values, cmdb_source=cmdb_source
    )


def validate_directory(directory: Path) -> None:
    try:
        if not directory.is_absolute() or any(
            p.is_symlink() for p in (directory, *directory.parents)
        ):
            raise ValueError("Unsafe path")
        details = directory.stat()
        if (
            not stat.S_ISDIR(details.st_mode)
            or details.st_uid != os.getuid()
            or details.st_mode & 0o077
        ):
            raise ValueError("Unsafe directory")
    except (OSError, ValueError):
        raise ContextConfigurationError("Invalid private KIX research context directory.") from None


@lru_cache(maxsize=1)
def get_context() -> ResearchContext | None:
    if _desktop_context is not None:
        return _desktop_context
    raw = os.environ.get("KIX_MCP_CONTEXT_DIR")
    if raw is None:
        return None
    directory = Path(raw)
    if not raw or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", directory.name):
        raise ContextConfigurationError("Invalid private KIX research context directory.")
    validate_directory(directory)
    return ResearchContext(context_id=directory.name, directory=directory)
