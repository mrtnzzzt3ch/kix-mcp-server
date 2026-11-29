"""Local cross-plan exclusion for status operations on the same API target ticket."""

import fcntl
import hashlib
import os
from contextlib import contextmanager

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import read_private, reject_symlinks, secure_directory
from kix_mcp_server.writes import service


@contextmanager
def locked_target(target_url: str, ticket_id: int):
    key = hashlib.sha256(f"{target_url.rstrip('/')}\n{ticket_id}".encode()).hexdigest()
    secure_directory(service.directory())
    lock = service.directory() / f"state-target-{key}.lock"
    pending = service.directory() / f"state-target-{key}.pending.json"
    reject_symlinks(lock)
    descriptor = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "r+b") as stream:
        read_private(lock)
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise KixError("Another local status operation holds this ticket lock.") from None
        try:
            if pending.exists() or pending.is_symlink():
                read_private(pending)
                raise KixError("Ticket has an unresolved status outcome; manual review required.")
            yield pending
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)
