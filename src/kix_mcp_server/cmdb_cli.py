"""Local checks for the shared CMDB profile and the installed setup; no business writes."""

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check a CMDB profile or the installed setup; no KIX writes."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check_profile = sub.add_parser("check-profile", help="Validate a private CMDB profile offline.")
    check_profile.add_argument("profile", type=Path)
    check_setup = sub.add_parser("check-setup", help="Check STDIO and optionally KIX access.")
    check_setup.add_argument("--profile", type=Path, help="Optional private CMDB profile path")
    check_setup.add_argument("--live", action="store_true", help="Use the configured reader login")
    args = parser.parse_args(argv)
    if args.command == "check-setup":
        from kix_mcp_server.setup_check import setup_check

        return setup_check(args.profile, live=args.live)
    from kix_mcp_server.cmdb_profile import load_cmdb_profile
    from kix_mcp_server.context import ContextConfigurationError

    try:
        profile = load_cmdb_profile(args.profile.absolute())
    except ContextConfigurationError as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps({"valid": True, "class_count": len(profile.classes)}))
    return 0
