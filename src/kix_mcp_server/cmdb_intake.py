"""Bounded offline JSON inspection. No KIX settings, HTTP, shell or write imports."""

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

from kix_mcp_server.models.cmdb_intake import IntakeManifest

MAX_INPUT_BYTES = 1024 * 1024


class IntakeError(ValueError):
    """Controlled input error, never the raw parser/validation exception."""


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(value: str) -> None:
    raise ValueError("Non-JSON numeric constant")


def inspect_manifest(raw: bytes) -> dict:
    if len(raw) > MAX_INPUT_BYTES:
        raise IntakeError("CMDB input exceeds the permitted size.")
    try:
        data = json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=invalid_constant
        )
        manifest = IntakeManifest.model_validate(data)
    except (ValueError, RecursionError):
        raise IntakeError("Invalid CMDB exchange document; review format and evidence.") from None
    kinds = [fact.evidence.kind for fact in manifest.facts]
    return dict(
        contract_version=manifest.contract_version,
        input_sha256=hashlib.sha256(raw).hexdigest(),
        source_kind=manifest.source.kind,
        source_run_status=manifest.source.run_status,
        fact_count=len(kinds),
        declared_seen=kinds.count("G"),
        declared_reported=kinds.count("A"),
        unknown=kinds.count("O"),
        relation_count=len(manifest.relations),
        review_required=True,
        ready_for_write=False,
    )


def read_manifest(path: Path) -> bytes:
    if path.suffix != ".json":
        raise IntakeError("Expected a local JSON exchange document.")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise IntakeError("Expected a regular local JSON file.")
            raw = stream.read(MAX_INPUT_BYTES + 1)
    except OSError:
        raise IntakeError("Unable to read the local CMDB exchange document.") from None
    if len(raw) > MAX_INPUT_BYTES:
        raise IntakeError("CMDB input exceeds the permitted size.")
    return raw


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect a CMDB export offline; never write to KIX."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("document", type=Path)
    args = parser.parse_args(argv)
    try:
        result = inspect_manifest(read_manifest(args.document))
    except IntakeError as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0
