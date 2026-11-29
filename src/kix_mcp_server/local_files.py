"""Domain-neutral private files; retain historical errors and durable write semantics."""

import os
import stat
import tempfile
from pathlib import Path

from pydantic import BaseModel

from kix_mcp_server.api.errors import KixError


def reject_symlinks(path: Path) -> None:
    for item in (path.absolute(), *path.absolute().parents):
        if item.is_symlink():
            raise KixError("Seed paths must not contain symbolic links.")


def secure_directory(directory: Path) -> None:
    reject_symlinks(directory)
    missing = []
    current = directory
    while not current.exists():
        missing.append(current)
        current = current.parent
    for current in reversed(missing):
        current.mkdir(mode=0o700)
    details = directory.stat()
    if (
        not stat.S_ISDIR(details.st_mode)
        or details.st_uid != os.getuid()
        or details.st_mode & 0o077
    ):
        raise KixError("Seed directory must be owned by this user with permissions 0700.")


def read_private(path: Path, *, max_bytes: int = 65536) -> bytes:
    reject_symlinks(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as source:
        details = os.fstat(source.fileno())
        if (
            not stat.S_ISREG(details.st_mode)
            or details.st_uid != os.getuid()
            or details.st_mode & 0o077
        ):
            raise KixError("Seed files must be regular private files owned by this user.")
        content = source.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise KixError("Seed file exceeds the permitted size.")
    return content


def save_journal(path: Path, journal: BaseModel) -> None:
    reject_symlinks(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=".journal-", delete=False
        ) as output:
            temporary = Path(output.name)
            output.write(journal.model_dump_json().encode())
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        directory_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
