"""Independent local operator inspection/approval for private link plans; no KIX access."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.cli import SafeParser as _SafeParser
from kix_mcp_server.writes.link_store import approve_link_plan, inspect_link_plan


def main(argv=None):
    parser = _SafeParser(description="Inspect/approve one link plan locally; no KIX access.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "approve"):
        sub = commands.add_parser(command)
        sub.add_argument("--plan-id", required=True)
        if command == "approve":
            sub.add_argument("--sha256", required=True)
    args = parser.parse_args(argv)
    try:
        result = (
            inspect_link_plan(args.plan_id)
            if args.command == "show"
            else approve_link_plan(args.plan_id, args.sha256)
        )
    except (KixError, ValidationError, ValueError, OSError):
        parser._print_message("Local link approval failed; no KIX connection made.\n")
        return 2
    output = result.model_dump(mode="json")
    if args.command == "approve":
        output = {"approved": True, "plan": output}
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
