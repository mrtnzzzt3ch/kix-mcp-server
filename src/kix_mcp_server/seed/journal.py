"""Local-only durable journal and advisory lock; no distributed idempotency claim."""

import fcntl
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.seed import SeedModel, SeedPlan
from kix_mcp_server.seed.plan import plan_digest


class JournalEntry(SeedModel):
    status: Literal["pending", "confirmed"]
    ticket_id: int | None = Field(default=None, gt=0)


class SeedJournal(SeedModel):
    plan_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    entries: dict[str, JournalEntry] = Field(default_factory=dict)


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


@contextmanager
def locked_journal(directory: Path, plan: SeedPlan):
    secure_directory(directory)
    lock_path = directory / f"{plan.run_id}.lock"
    reject_symlinks(lock_path)
    descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as lock:
        details = os.fstat(lock.fileno())
        if (
            not stat.S_ISREG(details.st_mode)
            or details.st_mode & 0o077
            or details.st_uid != os.getuid()
        ):
            raise KixError("Seed lock must be a private regular file owned by this user.")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise KixError("Another local Apply holds this run's lock.") from None
        path = directory / f"{plan.run_id}.json"
        try:
            if path.exists() or path.is_symlink():
                try:
                    journal = SeedJournal.model_validate_json(read_private(path))
                except ValidationError:
                    raise KixError("Seed journal is invalid.") from None
                if (
                    journal.plan_digest != plan_digest(plan)
                    or set(journal.entries) != {str(i) for i in range(1, len(journal.entries) + 1)}
                    or any(
                        journal.entries[str(i)].status != "confirmed"
                        for i in range(1, len(journal.entries))
                    )
                    or any(
                        key not in {str(item.ordinal) for item in plan.items}
                        for key in journal.entries
                    )
                    or any(
                        entry.status == "confirmed" and entry.ticket_id is None
                        for entry in journal.entries.values()
                    )
                ):
                    raise KixError("Seed journal does not match this plan.")
            else:
                journal = SeedJournal(plan_digest=plan_digest(plan))
                save_journal(path, journal)
            yield path, journal
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
