"""Independent local operator approval; no KIX connection or secret arguments."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.cli import SafeParser as _SafeParser
from kix_mcp_server.writes.service import approve_plan, inspect_plan


def main(argv: list[str] | None = None) -> int:
    parser = _SafeParser(
        description="Approve one exact MCP ticket proposal locally, without KIX access."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="Inspect stored payload before approval; no KIX access")
    show.add_argument("--plan-id", required=True)
    approve = commands.add_parser("approve")
    approve.add_argument("--plan-id", required=True)
    approve.add_argument("--sha256", required=True)
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "show":
            preview = inspect_plan(arguments.plan_id)
        else:
            preview = approve_plan(arguments.plan_id, arguments.sha256)
    except (KixError, ValidationError, ValueError, OSError):
        parser._print_message("Local ticket approval failed; no KIX connection made.\n")
        return 2
    output = preview.model_dump(mode="json", by_alias=True)
    if arguments.command == "approve":
        output = {"approved": True, "plan": output}
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
