"""Translate static host form fields into bounded, credential-free writer policies."""

import json
from pathlib import Path

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.workbench_config import load_profile

TICKET_OPERATIONS = ("create_ticket", "add_note", "set_state", "set_fields")
ASSET_OPERATIONS = ("create_asset", "update_asset")
LINK_OPERATIONS = ("create_link", "remove_link")
OPERATIONS = TICKET_OPERATIONS + ASSET_OPERATIONS + LINK_OPERATIONS
TICKET_FIELDS = dict(
    note_channel_id="NOTE_CHANNEL_ID",
    agent_sender_type_id="AGENT_SENDER_TYPE_ID",
    allowed_queue_ids="QUEUE_IDS",
    allowed_state_ids="STATE_IDS",
    allowed_priority_ids="PRIORITY_IDS",
    allowed_type_ids="TYPE_IDS",
    allowed_target_state_ids="TARGET_STATE_IDS",
    allowed_target_queue_ids="TARGET_QUEUE_IDS",
    allowed_target_priority_ids="TARGET_PRIORITY_IDS",
    allowed_target_type_ids="TARGET_TYPE_IDS",
    allowed_target_owner_ids="TARGET_OWNER_IDS",
    allowed_target_responsible_ids="TARGET_RESPONSIBLE_IDS",
)
# Target lists belong to exactly one operation; the other ticket operations never read them.
TARGETS_OF = {"allowed_target_state_ids": "set_state"} | {
    key: "set_fields"
    for key in TICKET_FIELDS
    if key.startswith("allowed_target_") and key != "allowed_target_state_ids"
}
POLICY_KEYS = (
    *TICKET_FIELDS.values(),
    "ASSET_FIELDS",
    "ASSET_CHOICE_FIELDS",
    "ASSET_CONTACT_FIELDS",
    "ASSET_REFERENCE_FIELDS",
    "DEPLOYMENT_STATE_IDS",
    "INCIDENT_STATE_IDS",
    "LINK_TYPES",
)
ERROR = "Incomplete or invalid configuration for this operation; check the package dialog."
# Causes that disable every selected operation are named, without any configured value.
NO_PASSWORD = "The writer password is missing in the package dialog."
MIXED = (
    "A profile file is selected, so its policy must not be mixed with dialog fields. "
    "Empty these dialog fields or put their content into the profile file: "
)
MISMATCH = (
    "The selected profile file does not match the dialog's write context, API address or "
    "writer account."
)
UNREADABLE = "The selected profile file is missing, not private or not a valid profile."
NOT_IN_PROFILE = "This operation is not enabled in the selected profile file."


class Reason(ValueError):
    """A redacted, operator-readable cause; never carries configured values."""


def boolean(value):
    if value in (None, "", "false"):
        return False
    if value == "true":
        return True
    raise ValueError("Expected true or false")


def ids(value):
    raw = (value or "").strip()
    result = [int(v.strip()) for v in raw.split(",")] if raw else []
    if len(result) > 100 or len(set(result)) != len(result) or any(v < 1 for v in result):
        raise ValueError("Expected bounded unique positive IDs")
    return result


def asset_fields(value):
    result = {}
    for entry in (value or "").split(";"):
        key, paths = entry.strip().split(":")
        key = key.strip()
        if key in result:
            raise ValueError("Duplicate class")
        result[key] = [p.strip() for p in paths.split(",")]
    return result


def link_types(value):
    """`Source-Target:Type,Type; Source-Target:Type`; the model checks pairs and names."""
    result = {}
    for entry in (value or "").split(";"):
        pair, names = entry.strip().split(":", 1)
        pair = pair.strip()
        if pair in result:
            raise ValueError("Duplicate pair")
        result[pair] = [name.strip() for name in names.split(",")]
    return result


def parse_writer(values, *, cmdb_asset=None, cmdb_source=None):
    """Return valid operation subset, static errors and optional explicit policy source."""
    errors = {}
    try:
        if not boolean(values.get("WRITE_ENABLED")):
            return None, errors, None
    except ValueError:
        return None, {"writer": ERROR}, None
    selected = []
    for operation in OPERATIONS:
        try:
            if boolean(values.get(operation.upper())):
                selected.append(operation)
        except ValueError:
            errors[operation] = ERROR
    if not selected:
        return None, errors, None
    source = None
    try:
        if not values.get("WRITER_PASSWORD"):
            raise Reason(NO_PASSWORD)
        if values.get("PROFILE"):
            source = Path(values["PROFILE"])
            mixed = [key.lower() for key in POLICY_KEYS if values.get(key)]
            if mixed:
                raise Reason(MIXED + ", ".join(mixed) + ".")
            try:
                if not source.is_absolute():
                    raise KixError("No implicit source fallback")
                profile = load_profile(source)
            except KixError:
                raise Reason(UNREADABLE) from None
            if (
                profile.context_id != values.get("WRITER_CONTEXT", "writer")
                or str(profile.base_url).rstrip("/") != values.get("BASE_URL", "").rstrip("/")
                or profile.writer_login != values.get("WRITER_USERNAME")
            ):
                raise Reason(MISMATCH)
            data = profile.model_dump(mode="json")
            permitted = set(profile.operations)
            if cmdb_asset is not None:
                if (
                    profile.asset.fields
                    or profile.asset.choice_fields
                    or profile.asset.contact_fields
                    or profile.asset.reference_fields
                    or (profile.asset.deployment_state_ids or profile.asset.incident_state_ids)
                    or permitted.intersection(ASSET_OPERATIONS)
                ):
                    raise ValueError("Conflicting CMDB policy sources")
                permitted.update(ASSET_OPERATIONS)
            selected_allowed = [op for op in selected if op in permitted]
            errors |= {op: NOT_IN_PROFILE for op in selected if op not in permitted}
            selected = selected_allowed
        else:
            data = dict(
                schema_version=1,
                context_id=values.get("WRITER_CONTEXT", "writer"),
                base_url=values.get("BASE_URL"),
                writer_login=values.get("WRITER_USERNAME"),
            )
        valid = []
        for operation in selected:
            try:
                candidate = data.copy()
                if operation in TICKET_OPERATIONS:
                    if source is None:
                        # Keep target lists that earlier valid operations already checked.
                        ticket = dict(data.get("ticket") or {})
                        for key, field in TICKET_FIELDS.items():
                            if TARGETS_OF.get(key, operation) != operation:
                                continue
                            parsed = ids(values.get(field))
                            ticket[key] = (
                                (parsed[0] if len(parsed) == 1 else None)
                                if key in ("note_channel_id", "agent_sender_type_id")
                                else parsed
                            )
                        candidate["ticket"] = ticket
                elif operation in LINK_OPERATIONS:
                    if source is None:
                        candidate["link"] = dict(link_types=link_types(values.get("LINK_TYPES")))
                elif cmdb_asset is not None:
                    candidate["asset"] = cmdb_asset.model_dump(mode="json")
                elif source is None:
                    candidate["asset"] = dict(
                        fields=asset_fields(values.get("ASSET_FIELDS")),
                        choice_fields=json.loads(values.get("ASSET_CHOICE_FIELDS") or "{}"),
                        contact_fields=json.loads(values.get("ASSET_CONTACT_FIELDS") or "{}"),
                        reference_fields=json.loads(values.get("ASSET_REFERENCE_FIELDS") or "{}"),
                        deployment_state_ids=ids(values.get("DEPLOYMENT_STATE_IDS")),
                        incident_state_ids=ids(values.get("INCIDENT_STATE_IDS")),
                    )
                candidate["operations"] = [operation]
                parsed = WorkbenchProfile.model_validate_json(json.dumps(candidate))
                if operation in TICKET_OPERATIONS:
                    data["ticket"] = parsed.ticket.model_dump(mode="json")
                elif operation in LINK_OPERATIONS:
                    data["link"] = parsed.link.model_dump(mode="json")
                else:
                    data["asset"] = parsed.asset.model_dump(mode="json")
                valid.append(operation)
            except (ValueError, RecursionError):
                errors[operation] = ERROR
        if not valid:
            return None, errors, source
        data["operations"] = valid
        if cmdb_source is not None and set(valid).intersection(ASSET_OPERATIONS):
            data["cmdb_profile_path"] = str(cmdb_source)
        return WorkbenchProfile.model_validate_json(json.dumps(data)), errors, source
    except Reason as reason:
        return None, errors | {op: str(reason) for op in selected}, source
    except (ValueError, OSError, RecursionError, KixError):
        return None, errors | {op: ERROR for op in selected}, source
