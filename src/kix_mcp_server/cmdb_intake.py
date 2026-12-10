"""Offline inspect/export and explicit lazy read comparison; no business writes."""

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


def read_manifest(path: Path, *, suffixes: tuple[str, ...] = (".json",)) -> bytes:
    if path.suffix not in suffixes:
        raise IntakeError("Unexpected local CMDB file format.")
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
        description="Inspect/export/compare CMDB evidence or prepare a plan; no KIX writes."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check_profile = sub.add_parser("check-profile")
    check_profile.add_argument("profile", type=Path)
    check_setup = sub.add_parser("check-setup", help="Check STDIO and optionally KIX access.")
    check_setup.add_argument("--profile", type=Path, help="Optional private CMDB profile path")
    check_setup.add_argument("--live", action="store_true", help="Use the configured reader login")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("document", type=Path)
    export = sub.add_parser("export-systemanalyse")
    export.add_argument("document", type=Path)
    export.add_argument("--review", type=Path, required=True)
    export.add_argument("--output", type=Path, required=True)
    compare = sub.add_parser("compare")
    compare.add_argument("document", type=Path)
    compare.add_argument("--binding", type=Path, required=True)
    compare.add_argument("--report", type=Path)
    prepare = sub.add_parser("prepare-update")
    prepare.add_argument("document", type=Path)
    prepare.add_argument("--binding", type=Path, required=True)
    prepare.add_argument("--selection", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "check-setup":
        from kix_mcp_server.setup_check import setup_check

        return setup_check(args.profile, live=args.live)
    if args.command == "check-profile":
        from kix_mcp_server.cmdb_profile import load_cmdb_profile
        from kix_mcp_server.context import ContextConfigurationError

        try:
            profile = load_cmdb_profile(args.profile.absolute())
        except ContextConfigurationError as error:
            print(str(error), file=sys.stderr)
            return 2
        print(json.dumps({"valid": True, "class_count": len(profile.classes)}))
        return 0
    try:
        if args.command == "inspect":
            result = inspect_manifest(read_manifest(args.document))
        elif args.command == "export-systemanalyse":
            from kix_mcp_server.cmdb_export import export_systemanalyse
            from kix_mcp_server.cmdb_files import read_local, write_private_json

            manifest, result = export_systemanalyse(
                read_local(args.document, (".yaml", ".yml")), read_manifest(args.review)
            )
            result["manifest_sha256"] = write_private_json(
                args.output, manifest.model_dump(mode="json")
            )
        elif args.command == "compare":
            import asyncio

            from kix_mcp_server.cmdb_files import write_private_json
            from kix_mcp_server.cmdb_reconcile import compare_manifest, public_summary

            report = asyncio.run(
                compare_manifest(read_manifest(args.document), read_manifest(args.binding))
            )
            if args.report is not None:
                write_private_json(args.report, report)
            result = public_summary(report)
        else:
            import asyncio

            from kix_mcp_server.cmdb_prepare import prepare_from_manifest

            result = asyncio.run(
                prepare_from_manifest(
                    read_manifest(args.document),
                    read_manifest(args.binding),
                    read_manifest(args.selection),
                )
            )
    except IntakeError as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0
