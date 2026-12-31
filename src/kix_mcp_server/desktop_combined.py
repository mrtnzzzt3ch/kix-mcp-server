"""One host dialog, separate credential sources, existing independent local approvals."""

import json
import os
import re
import sys
from importlib.metadata import version
from pathlib import Path

from mcp.types import ToolAnnotations

from kix_mcp_server import workbench_config as config
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.context import ContextConfigurationError, bind_desktop_reader
from kix_mcp_server.dialog_config import parse_writer
from kix_mcp_server.local_files import save_journal, secure_directory
from kix_mcp_server.models.workbench import AssetPolicy as WriterAssetPolicy
from kix_mcp_server.server import create_server
from kix_mcp_server.workbench_review import install_launcher

PACKAGE_MODULES = (
    "connection",
    "tickets",
    "ticket_history",
    "assets",
    "contacts",
    "organisations",
    "ticket_asset_links",
    "faq_categories",
    "asset_links",
    "ticket_create",
    "ticket_notes",
    "ticket_states",
    "asset_create",
    "asset_update",
    "link_writes",
    "ticket_fields",
)

_errors = {}
_policy_source = None


def kix_writer_info() -> dict:
    """Local package setup status, never a KIX connection or permission test.

    Correct configuration in the extension dialog. Open the local helper independently for
    proposal approval/closure only. Never provide passwords in chat. No MCP approval exists.
    """
    state = config._active
    return dict(
        name="kix-mcp-server",
        version=version("kix-mcp-server"),
        transport="stdio",
        configuration_source="package_dialog",
        configuration_errors=_errors,
        # Where the write policy comes from; a profile file excludes the dialog policy fields.
        policy_source=_policy_source,
        enabled_operations=[] if state is None else list(state.expected_profile.operations),
        context_id=None if state is None else state.context_id,
        profile="disabled" if state is None else "dialog_snapshot",
        approval="independent_local_review_required",
        helper_path=None
        if state is None
        else str(state.root / "launcher" / state.context_id / "KIX Freigabe.command"),
        kix_connection="not_checked",
    )


def bootstrap():
    global _errors, _policy_source
    values = {
        key.removeprefix("KIX_PACKAGE_"): os.environ.pop(key)
        for key in tuple(os.environ)
        if key.startswith("KIX_PACKAGE_")
    }
    label = values.get("CONTEXT", "desktop")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", label):
        raise ContextConfigurationError("Invalid package context identifier.")
    reader_keys = {
        key: key
        for key in (
            "BASE_URL",
            "USERNAME",
            "PASSWORD",
            "ASSET_DISCOVERY_ENABLED",
            "ASSET_SCHEMA_CLASS_IDS",
            "ASSET_IDENTITY_FIELDS",
        )
    }
    reader_keys["ASSET_READER_FIELDS"] = "ASSET_FIELDS"
    reader_keys["ASSET_READER_CHOICES"] = "ASSET_CHOICE_FIELDS"
    # Cleared optional host text fields mean no additional reader permission.
    for key, default in (
        ("ASSET_SCHEMA_CLASS_IDS", "[]"),
        ("ASSET_IDENTITY_FIELDS", "{}"),
        ("ASSET_READER_FIELDS", "{}"),
        ("ASSET_READER_CHOICES", "{}"),
    ):
        if key in values and not values[key].strip():
            values[key] = default
    cmdb_source = None
    cmdb_asset = None
    if values.get("CMDB_PROFILE"):
        from kix_mcp_server.cmdb_profile import load_cmdb_profile

        reader_inputs = (
            ("ASSET_DISCOVERY_ENABLED", "false"),
            ("ASSET_SCHEMA_CLASS_IDS", "[]"),
            ("ASSET_IDENTITY_FIELDS", "{}"),
            ("ASSET_READER_FIELDS", "{}"),
            ("ASSET_READER_CHOICES", "{}"),
        )
        writer_inputs = (
            "ASSET_FIELDS",
            "ASSET_CHOICE_FIELDS",
            "ASSET_CONTACT_FIELDS",
            "ASSET_REFERENCE_FIELDS",
            "DEPLOYMENT_STATE_IDS",
            "INCIDENT_STATE_IDS",
        )
        if any(
            values.get(key, "").strip() not in ("", default) for key, default in reader_inputs
        ) or any(values.get(key, "").strip() for key in writer_inputs):
            raise ContextConfigurationError("Use one CMDB policy source in the package dialog.")
        cmdb_source = Path(values["CMDB_PROFILE"])
        cmdb = load_cmdb_profile(cmdb_source)
        cmdb.check_target(values.get("BASE_URL"))
        reader = cmdb.reader()
        values.update(
            ASSET_DISCOVERY_ENABLED=json.dumps(reader["discovery_enabled"]),
            ASSET_SCHEMA_CLASS_IDS=json.dumps(reader["schema_class_ids"]),
            ASSET_IDENTITY_FIELDS=json.dumps(reader["identity_fields"]),
            ASSET_READER_FIELDS=json.dumps(reader["fields"]),
            ASSET_READER_CHOICES=json.dumps(reader["choice_fields"]),
        )
        writer = cmdb.writer()
        cmdb_asset = WriterAssetPolicy(
            fields=writer["asset_fields"],
            choice_fields=writer["asset_choice_fields"],
            deployment_state_ids=cmdb.deployment_state_ids,
            incident_state_ids=cmdb.incident_state_ids,
        )
    bind_desktop_reader(
        label,
        tuple(
            ("kix_" + target.lower(), values[source])
            for source, target in reader_keys.items()
            if source in values
        ),
        cmdb_source=cmdb_source,
    )
    profile, _errors, source = parse_writer(values, cmdb_asset=cmdb_asset, cmdb_source=cmdb_source)
    _policy_source = (
        "profile_file" if source is not None else "dialog" if profile or _errors else None
    )
    if profile is not None:
        try:
            root = config.default_root()
            path = root / "dialog-profiles" / f"{profile.context_id}.json"
            if source is not None and source.resolve() == path.resolve():
                raise KixError("Expert source must remain separate from the dialog snapshot.")
            state = config.activate(
                profile.context_id,
                path,
                values.get("WRITER_PASSWORD"),
                allow_desktop_reader=True,
                dialog_profile=True,
            )
            secure_directory(path.parent)
            if path.exists():
                previous = config.load_profile(path)
                if previous.context_id != profile.context_id:
                    raise KixError("Refusing to replace another context profile.")
            if source is not None:
                original = config.load_profile(source)
                compared = profile
                if cmdb_source is not None:
                    compared = profile.model_copy(
                        update={
                            "operations": tuple(
                                op
                                for op in profile.operations
                                if op not in ("create_asset", "update_asset")
                            ),
                            "asset": original.asset,
                            "cmdb_profile_path": original.cmdb_profile_path,
                        }
                    )
                if (
                    any(op not in original.operations for op in compared.operations)
                    or original.model_copy(update={"operations": compared.operations}) != compared
                ):
                    raise KixError("Selected profile changed during dialog setup.")
                state.profile_source = (source, original.model_dump_json())
            save_journal(path, profile)
            state.expected_profile = profile
            install_launcher()
        except (KixError, ValueError, OSError, RecursionError):
            config._active = None
            _errors |= {
                op: "Private writer workspace unavailable; check local setup."
                for op in profile.operations
            }
    server = create_server(modules=PACKAGE_MODULES)
    server.tool(
        annotations=ToolAnnotations(
            readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
        )
    )(kix_writer_info)
    return server


def main():
    try:
        server = bootstrap()
    except (ContextConfigurationError, KixError, OSError, ValueError):
        print(
            "Package setup failed; check the extension dialog. No KIX connection.", file=sys.stderr
        )
        raise SystemExit(2) from None
    server.run(transport="stdio", show_banner=False)
