"""Independent local operator inspection/approval for private asset proposals."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.cli import SafeParser as _SafeParser
from kix_mcp_server.writes.asset_store import approve_asset_plan, inspect_asset_plan


def main(argv=None):
    parser = _SafeParser(description="Inspect/approve one asset plan locally; no KIX access.")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("show", "approve"):
        sub = commands.add_parser(command)
        sub.add_argument("--plan-id", required=True)
        if command == "approve":
            sub.add_argument("--sha256", required=True)
    args = parser.parse_args(argv)
    try:
        result = (
            inspect_asset_plan(args.plan_id)
            if args.command == "show"
            else approve_asset_plan(args.plan_id, args.sha256)
        )
    except (KixError, ValidationError, ValueError, OSError):
        parser._print_message("Local asset approval failed; no KIX connection made.\n")
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
