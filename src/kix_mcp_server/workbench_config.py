"""Process-bound desktop writer source; never consult ambient credentials or dotenv."""

import hashlib
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

from pydantic import SecretStr

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.local_files import read_private, secure_directory
from kix_mcp_server.models.base import StrictModel
from kix_mcp_server.models.local_binding import LocalPlanBinding


class Workspace(StrictModel):
    workspace_id: str


@dataclass
class Workbench:
    context_id: str
    root: Path
    workspace_id: str
    profile_path: Path
    password: SecretStr | None = field(repr=False)
    identity: tuple[str, str] | None = None
    allow_desktop_reader: bool = False
    dialog_profile: bool = False
    expected_profile: object | None = field(default=None, repr=False)
    profile_source: tuple[Path, str] | None = field(default=None, repr=False)


_active: Workbench | None = None


def default_root() -> Path:
    return Path.home() / "Library/Application Support/kix-mcp-server/workbench"


def load_profile(path):
    from kix_mcp_server.models.workbench import WorkbenchProfile

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate key")
            result[key] = value
        return result

    try:
        raw = read_private(path)
        json.loads(raw, object_pairs_hook=unique)
        return WorkbenchProfile.model_validate_json(raw)
    except (ValueError, OSError, RecursionError, KixError):
        raise KixError(
            "Invalid or missing private workbench profile; use the local setup helper."
        ) from None


def activate(
    context_id,
    selected_profile=None,
    password=None,
    *,
    root=None,
    allow_desktop_reader=False,
    dialog_profile=False,
):
    global _active
    from kix_mcp_server.context import get_context

    if _active is not None:
        raise KixError("Workbench is already bound to this process.")
    reader = get_context()
    compatible_reader = allow_desktop_reader and reader is not None and reader.reader is not None
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", context_id) or (
        reader is not None and not compatible_reader
    ):
        raise KixError("Invalid workbench context or conflicting research context.")
    root = default_root() if root is None else root
    if not root.is_absolute():
        raise KixError("Workbench workspace must be absolute.")
    secure_directory(root)
    path = root / "workspace.json"
    if not path.exists() and any(root.iterdir()):
        raise KixError("Missing workspace identity in nonempty directory; manual review required.")
    # O_EXCL gives concurrent first starts a single shared identity; never overwrite it.
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "w") as output:
            output.write(Workspace(workspace_id=uuid.uuid4().hex).model_dump_json())
            output.flush()
            os.fsync(output.fileno())
    workspace = Workspace.model_validate_json(read_private(path))
    LocalPlanBinding(
        workspace_id=workspace.workspace_id, context_id=context_id, profile_sha256="0" * 64
    )
    profile = (
        Path(selected_profile)
        if selected_profile is not None
        else root / "profiles" / f"{context_id}.json"
    )
    if not profile.is_absolute():
        raise KixError("Workbench profile path must be absolute.")
    _active = Workbench(
        context_id,
        root,
        workspace.workspace_id,
        profile,
        None if password is None else SecretStr(password),
    )
    _active.allow_desktop_reader = allow_desktop_reader
    _active.dialog_profile = dialog_profile
    return _active


def get_profile():
    state = _active
    if state is None:
        raise KixError("No active workbench context.")
    try:
        workspace = Workspace.model_validate_json(read_private(state.root / "workspace.json"))
    except (OSError, ValueError):
        raise KixError("Workbench workspace identity is unavailable.") from None
    if workspace.workspace_id != state.workspace_id:
        raise KixError("Workbench workspace identity changed.")
    profile = load_profile(state.profile_path)
    if state.expected_profile is not None and profile != state.expected_profile:
        raise KixError(
            "Package dialog profile changed outside the dialog; restart with checked settings."
        )
    if state.profile_source is not None:
        source, expected = state.profile_source
        if load_profile(source).model_dump_json() != expected:
            raise KixError("Selected dialog profile changed; restart with checked settings.")
    if profile.context_id != state.context_id:
        raise KixError("Workbench profile context does not match.")
    identity = (str(profile.base_url), profile.writer_login)
    if state.identity is not None and identity != state.identity:
        raise KixError("Workbench target or account changed; restart required.")
    state.identity = identity
    return profile


def require_operation(operation):
    profile = get_profile()
    if operation not in profile.operations:
        raise KixError("This operation is disabled in the workbench profile.")
    if operation in ("create_asset", "update_asset") and profile.cmdb_profile_path is not None:
        from kix_mcp_server.cmdb_profile import load_cmdb_profile

        try:
            cmdb = load_cmdb_profile(Path(profile.cmdb_profile_path))
            cmdb.check_target(profile.base_url)
        except ValueError:
            raise KixError("Selected CMDB profile changed or is unavailable; restart.") from None
        if cmdb.writer() != {
            "asset_fields": profile.asset.fields,
            "asset_choice_fields": profile.asset.choice_fields,
            "asset_deployment_state_ids": profile.asset.deployment_state_ids,
            "asset_incident_state_ids": profile.asset.incident_state_ids,
        }:
            raise KixError("Selected CMDB profile changed; restart with checked settings.")
    return profile


def current_binding(operation):
    if _active is None:
        return None
    p = require_operation(operation)
    raw = json.dumps(p.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return LocalPlanBinding(
        workspace_id=_active.workspace_id,
        context_id=_active.context_id,
        profile_sha256=hashlib.sha256(raw.encode()).hexdigest(),
    )


def policy_settings(operation):
    p = require_operation(operation)
    values = p.ticket.model_dump() | dict(
        base_url=p.base_url,
        username=p.writer_login,
        notes_enabled="add_note" in p.operations,
        state_change_enabled="set_state" in p.operations,
        ticket_fields_enabled="set_fields" in p.operations,
        **p.ticket.field_targets(),
        asset_fields=p.asset.fields,
        asset_choice_fields=p.asset.choice_fields,
        asset_contact_fields=p.asset.contact_fields,
        asset_reference_fields=p.asset.reference_fields,
        asset_deployment_state_ids=p.asset.deployment_state_ids,
        asset_incident_state_ids=p.asset.incident_state_ids,
        link_types=p.link.link_types,
    )

    def require_type(source_object, target_object, link_type):
        if link_type not in p.link.link_types.get(f"{source_object}-{target_object}", ()):
            raise KixError("Link pair or type is not in the local allowlist.")

    # Same paths() validator behavior without manufacturing a credential for offline approval.
    def paths(class_id):
        if type(class_id) is not int or str(class_id) not in p.asset.fields:
            raise KixError("Asset class is not approved in the workbench profile.")
        return p.asset.fields[str(class_id)]

    return SimpleNamespace(**values, paths=paths, require_type=require_type)


def settings_values(settings_cls):
    if settings_cls.__name__ not in (
        "WriteSwitch",
        "WriteSettings",
        "AssetWriteSwitch",
        "AssetWriteSettings",
        "LinkWriteSwitch",
        "LinkWriteSettings",
    ):
        raise KixError("This settings source is disabled in workbench mode.")
    p = get_profile()
    if settings_cls.__name__ == "LinkWriteSwitch":
        linked = bool({"create_link", "remove_link"} & set(p.operations))
        return dict(enabled=bool(p.operations), links_enabled=linked)
    if settings_cls.__name__.endswith("Switch"):
        return (
            dict(
                enabled=bool(p.operations),
                asset_create_enabled="create_asset" in p.operations,
                asset_update_enabled="update_asset" in p.operations,
            )
            if settings_cls.__name__ == "AssetWriteSwitch"
            else dict(enabled=bool(p.operations))
        )
    if _active.password is None or not _active.password.get_secret_value():
        raise KixError("Missing workbench password; configure it locally and restart.")
    values = dict(base_url=p.base_url, username=p.writer_login, password=_active.password)
    if settings_cls.__name__ == "LinkWriteSettings":
        values |= dict(link_types=p.link.link_types)
    elif settings_cls.__name__ == "WriteSettings":
        values |= p.ticket.model_dump() | dict(
            notes_enabled="add_note" in p.operations,
            state_change_enabled="set_state" in p.operations,
            ticket_fields_enabled="set_fields" in p.operations,
        )
    else:
        values |= dict(
            asset_fields=p.asset.fields,
            asset_choice_fields=p.asset.choice_fields,
            asset_contact_fields=p.asset.contact_fields,
            asset_reference_fields=p.asset.reference_fields,
            asset_deployment_state_ids=p.asset.deployment_state_ids,
            asset_incident_state_ids=p.asset.incident_state_ids,
        )
    return values
