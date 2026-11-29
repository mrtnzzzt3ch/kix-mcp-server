"""Process-bound technical context selection; only directory metadata, never credentials."""

import os
import re
import stat
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


class ContextConfigurationError(ValueError):
    """Static, redacted context/configuration error."""


@dataclass(frozen=True)
class ResearchContext:
    context_id: str
    directory: Path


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
    raw = os.environ.get("KIX_MCP_CONTEXT_DIR")
    if raw is None:
        return None
    directory = Path(raw)
    if not raw or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", directory.name):
        raise ContextConfigurationError("Invalid private KIX research context directory.")
    validate_directory(directory)
    return ResearchContext(context_id=directory.name, directory=directory)
