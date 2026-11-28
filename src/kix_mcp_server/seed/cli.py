"""Offline-first synthetic test-data CLI; never adds write tools to MCP."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from pydantic import Field, HttpUrl, ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.seed import SeedWriter
from kix_mcp_server.models.seed import SeedModel, SeedPlan
from kix_mcp_server.seed.config import SeedSettings
from kix_mcp_server.seed.journal import (
    locked_journal,
    read_private,
    reject_symlinks,
    secure_directory,
)
from kix_mcp_server.seed.plan import build_plan, plan_digest
from kix_mcp_server.seed.runner import apply_plan


class SafetyReview(SeedModel):
    """Operator evidence record, not an automated isolation attestation."""

    plan_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    target_url: HttpUrl
    writer_login: str = Field(min_length=1, max_length=256)
    mail_isolation_evidence: str = Field(min_length=32, max_length=2048)
    automation_evidence: str = Field(min_length=32, max_length=2048)
    identity_mapping_evidence: str = Field(min_length=32, max_length=2048)


class _SafeParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage()
        self.exit(2, "Invalid seed arguments. Never pass credentials on the command line.\n")


def _parser() -> argparse.ArgumentParser:
    parser = _SafeParser(description="Plan synthetic KIX data offline; explicit Apply only.")
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Offline preview: no credentials or network")
    plan.add_argument("--run-id", required=True)
    plan.add_argument("--target-url", required=True)
    plan.add_argument("--writer-login", required=True)
    plan.add_argument("--count", type=int, default=3)
    for key in ("queue", "state", "priority", "type", "channel", "sender-type"):
        plan.add_argument(f"--{key}-id", type=int, required=True)
    plan.add_argument("--output", type=Path, required=True)
    apply = commands.add_parser(
        "apply", help="Apply reviewed plan using separate local writer credentials"
    )
    apply.add_argument("--plan", type=Path, required=True)
    apply.add_argument("--target-url", required=True)
    apply.add_argument("--approve-sha256", required=True)
    apply.add_argument("--safety-review", type=Path, required=True)
    apply.add_argument("--journal-dir", type=Path, required=True)
    return parser


def _write_new(path: Path, content: str) -> None:
    secure_directory(path.parent)
    reject_symlinks(path)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        output.write(content)
        output.flush()
        os.fsync(output.fileno())


async def _apply(plan: SeedPlan, settings: SeedSettings, directory: Path) -> int:
    with locked_journal(directory, plan) as locked:
        try:
            async with SeedWriter(settings) as writer:
                result = await apply_plan(plan, writer, directory, _locked=locked)
        except KixError as exc:
            print(json.dumps({"error": str(exc)}))
            return 1
    print(result.model_dump_json())
    return 1 if result.error else 0


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "plan":
            values = vars(arguments).copy()
            values.pop("command")
            output = values.pop("output")
            plan = build_plan(**values)
            _write_new(output, plan.model_dump_json(indent=2))
            print(
                json.dumps(
                    {
                        "tickets": len(plan.items),
                        "articles": len(plan.items),
                        "target": str(plan.target_url),
                        "sha256": plan_digest(plan),
                        "payloads": [
                            item.ticket.model_dump(mode="json", by_alias=True)
                            for item in plan.items
                        ],
                    }
                )
            )
            return 0
        plan = SeedPlan.model_validate_json(read_private(arguments.plan))
        digest = plan_digest(plan)
        if arguments.approve_sha256 != digest or arguments.target_url.rstrip("/") != str(
            plan.target_url
        ).rstrip("/"):
            raise ValueError("Plan binding mismatch")
        review = SafetyReview.model_validate_json(read_private(arguments.safety_review))
        if (
            review.plan_digest != digest
            or review.target_url != plan.target_url
            or review.writer_login != plan.writer_login
        ):
            raise ValueError("Safety review binding mismatch")
        settings = SeedSettings()
        if (
            str(settings.base_url).rstrip("/") != str(plan.target_url).rstrip("/")
            or settings.username != plan.writer_login
        ):
            raise ValueError("Writer binding mismatch")
        return asyncio.run(_apply(plan, settings, arguments.journal_dir))
    except (ValidationError, ValueError):
        parser._print_message("Invalid seed plan, review, binding or writer configuration.\n")
        return 2
    except KixError as exc:
        parser._print_message(str(exc) + "\n")
        return 2
    except OSError:
        parser._print_message("Seed file or journal I/O failed; no automatic retry.\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
