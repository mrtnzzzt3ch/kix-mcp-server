"""Value-free aggregate reports sharing the writer's existing schema/value validators."""

from typing import Literal

from pydantic import ConfigDict, Field

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_choices import CatalogSelection, choice_id
from kix_mcp_server.models.asset_contact_writes import ContactSelection, ContactSelections
from kix_mcp_server.models.asset_references import AssetSelection, AssetSelections
from kix_mcp_server.models.asset_schema import (
    REFERENCES,
    build_data,
    canonical,
    flat_data,
    row_problem,
    validate_paths,
    validate_value,
)
from kix_mcp_server.models.asset_writes import AssetVersionPayload
from kix_mcp_server.models.base import StrictModel

# Typed argument per reference type: single model/key and complete-list model/key.
SELECTIONS = {
    "Contact": ((ContactSelection, "contact_id"), (ContactSelections, "contact_ids")),
    "CIClassReference": ((AssetSelection, "asset_id"), (AssetSelections, "asset_ids")),
}


def typed_argument(field):
    return SELECTIONS[field.input_type][field.maximum > 1]


class AssetIssue(StrictModel):
    code: str
    path: str = Field(max_length=260)
    message: str


class AssetValidationReport(StrictModel):
    model_config = ConfigDict(frozen=False)
    operation: Literal["create_asset", "update_asset"]
    checked: bool = False
    ready_for_prepare: bool = False
    issues: list[AssetIssue] = Field(default_factory=list, max_length=130)
    unchanged: list[str] = Field(default_factory=list, max_length=23)
    approval_required: bool = True


def issue(code, path, message):
    return AssetIssue(code=code, path=path, message=message)


def assess_version(schema, paths, *, old, attributes, name, deployment_state_id, incident_state_id):
    """Return issues and a private payload. Never persist or expose the merged Data."""
    issues = []
    try:
        allowed = validate_paths(schema, paths)
    except KixError:
        return [
            issue(
                "policy_blocked",
                "@attributes",
                "Configured asset fields are missing or unsupported in this definition.",
            )
        ], None
    if not isinstance(name, str) or not name.strip() or len(name) > 128 or not name.isprintable():
        issues.append(
            issue(
                "missing_required" if name is None else "invalid_value",
                "@name",
                "Asset name requires non-empty printable text up to 128 characters.",
            )
        )
    for key, value in (
        ("@deployment_state_id", deployment_state_id),
        ("@incident_state_id", incident_state_id),
    ):
        if type(value) is not int or value < 1:
            issues.append(
                issue(
                    "missing_required" if value is None else "invalid_value",
                    key,
                    "A positive asset status ID is required.",
                )
            )
    values = dict(old)
    if len(attributes) > 20:
        issues.append(
            issue(
                "limit_exceeded",
                "@attributes",
                "At most 20 selected asset attributes are supported.",
            )
        )
    for path, value in list(attributes.items())[:20]:
        if path not in allowed:
            field = next((f for f in schema.fields if f.path == path), None)
            code = "unsupported_field" if field and not field.supported else "policy_blocked"
            issues.append(
                issue(
                    code,
                    path if len(path) <= 260 else "@attributes",
                    "Asset attribute is unsupported or not in the local write allowlist.",
                )
            )
            continue
        try:
            if allowed[path].input_type == "GeneralCatalog":
                selection = (
                    value
                    if isinstance(value, CatalogSelection)
                    else CatalogSelection.model_validate(value)
                )
                value = selection.catalog_item_id
                if path in old and old[path] != "" and choice_id(old[path]) == value:
                    value = old[path]
            elif allowed[path].input_type in SELECTIONS:
                model, key = typed_argument(allowed[path])
                chosen = value if isinstance(value, model) else model.model_validate(value)
                value = getattr(chosen, key)
                same = REFERENCES[allowed[path].input_type][1]
                if same(old.get(path)) == same(value):
                    value = old[path]
            values[path] = validate_value(allowed[path], value)
        except (KixError, ValueError) as error:
            message = (
                str(error)
                if isinstance(error, KixError)
                else f"A typed {typed_argument(allowed[path])[1]} selection is required."
                if allowed[path].input_type in SELECTIONS
                else "A typed catalog_item_id selection is required."
            )
            issues.append(issue("invalid_value", path, message))
    fields = {f.path: f for f in schema.fields}
    for f in schema.fields:
        parts = f.path.split(".")
        active = all(
            fields[".".join(parts[:i])].input_type == "Dummy"
            and fields[".".join(parts[:i])].maximum == 1
            for i in range(1, len(parts))
        )
        if active and f.required:
            if not f.supported and not (f.input_type == "Dummy" and f.maximum == 1):
                issues.append(
                    issue(
                        "unsupported_field",
                        f.path,
                        "Class requires an unsupported field; creation/update is blocked.",
                    )
                )
            elif f.supported and f.path not in values and f.path not in attributes:
                issues.append(
                    issue("missing_required", f.path, "Required simple asset field is missing.")
                )
    problem = row_problem(values, schema)
    if problem is not None:
        issues.append(issue("missing_required", *problem))
    if issues:
        return issues, None
    data = build_data(values, schema)
    if len(canonical(data).encode()) > 16000:
        return [
            issue("limit_exceeded", "@attributes", "Asset write data exceeds the supported size.")
        ], None
    return [], AssetVersionPayload(
        Name=name, DeplStateID=deployment_state_id, InciStateID=incident_state_id, Data=data
    )


def unchanged_fields(schema, old, attributes, payload, before):
    normalized = flat_data(payload.Data, schema)
    unchanged = [key for key in attributes if old.get(key) == normalized.get(key)]
    for key, value in (
        ("@name", payload.Name),
        ("@deployment_state_id", payload.DeplStateID),
        ("@incident_state_id", payload.InciStateID),
    ):
        if before[key] == value:
            unchanged.append(key)
    return unchanged
