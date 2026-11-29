"""Bounded local input and immutable private JSON output; no config or network."""

import hashlib
import json
import os
from pathlib import Path

from kix_mcp_server.cmdb_intake import IntakeError, read_manifest


def read_local(path: Path, suffixes: tuple[str, ...]) -> bytes:
    return read_manifest(path, suffixes=suffixes)


def private_json_bytes(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()


def write_private_json(path: Path, data: dict) -> str:
    raw = private_json_bytes(data)
    if any(parent.is_symlink() for parent in path.absolute().parents):
        raise IntakeError("CMDB output parent must not be a symlink.")
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        raise IntakeError(
            "Unable to create private CMDB output; existing files are not replaced."
        ) from None
    return hashlib.sha256(raw).hexdigest()
