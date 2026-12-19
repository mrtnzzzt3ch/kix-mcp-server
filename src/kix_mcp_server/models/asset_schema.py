"""Bounded schema descriptors, selected projections and loss-averse simple-field round trips."""

import hashlib
import json
import re
from datetime import datetime

from pydantic import Field

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_choices import catalog_name, choice_id
from kix_mcp_server.models.asset_contact_writes import contact_id, contact_ids
from kix_mcp_server.models.base import StrictModel

SIMPLE = {"Text", "TextArea", "Date", "DateTime"}
PATH = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}(?:\.[A-Za-z][A-Za-z0-9_]{0,63}){0,3}")


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def fingerprint(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class AssetField(StrictModel):
    path: str
    label: str
    input_type: str
    required: bool
    minimum: int
    maximum: int
    supported: bool
    searchable: bool | None = None
    catalog_class: str | None = None
    max_length: int = Field(default=2000, ge=1, le=2000)


class AssetSchema(StrictModel):
    class_id: int = Field(gt=0)
    definition_id: int = Field(gt=0)
    definition_version: int = Field(gt=0)
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    fields: list[AssetField] = Field(max_length=100)


def parse_schema(raw: object, class_id: int) -> AssetSchema:
    if not isinstance(raw, dict):
        raise KixError("Invalid asset class definition.")
    for key in ("ClassID", "DefinitionID", "Version"):
        if type(raw.get(key)) is not int or raw[key] < 1:
            raise KixError("Invalid asset definition identifiers.")
    if raw["ClassID"] != class_id:
        raise KixError("Asset definition belongs to a different class.")
    fields = []
    seen = set()

    def visit(nodes, prefix="", simple_parent=True, depth=0):
        if not isinstance(nodes, list) or depth > 3:
            raise KixError("Unsupported asset definition structure or depth.")
        for node in nodes:
            if not isinstance(node, dict) or len(fields) >= 100:
                raise KixError("Asset definition exceeds the supported field structure.")
            key = node.get("Key")
            if (
                not isinstance(key, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", key)
                or key in seen
            ):
                raise KixError("Invalid or ambiguous asset definition key.")
            seen.add(key)
            path = prefix + "." + key if prefix else key
            inp = node.get("Input")
            label = node.get("Name", key)
            if (
                not isinstance(inp, dict)
                or not isinstance(inp.get("Type"), str)
                or len(inp["Type"]) > 64
                or not isinstance(label, str)
                or len(label) > 256
            ):
                raise KixError("Invalid asset field descriptor.")
            minimum, maximum = node.get("CountMin", 0), node.get("CountMax", 1)
            if (
                type(minimum) is not int
                or type(maximum) is not int
                or not 0 <= minimum <= maximum <= 100
                or maximum < 1
            ):
                raise KixError("Invalid asset field cardinality.")
            required = inp.get("Required", 0)
            if required not in (0, 1, False, True) or isinstance(required, str):
                raise KixError("Invalid asset required-field descriptor.")
            length = inp.get("MaxLength", 0)
            if type(length) is not int or length < 0:
                raise KixError("Invalid asset text length constraint.")
            searchable = node.get("Searchable")
            if searchable is not None and (
                type(searchable) not in (int, bool) or searchable not in (0, 1)
            ):
                raise KixError("Invalid asset searchability descriptor.")
            sub = node.get("Sub")
            catalog = inp.get("Class") if inp["Type"] == "GeneralCatalog" else None
            if catalog is not None:
                try:
                    catalog_name(catalog)
                except (ValueError, TypeError):
                    raise KixError("Invalid asset catalog class descriptor.") from None
            supported = (
                simple_parent
                and not sub
                and (
                    inp["Type"] in SIMPLE
                    and maximum <= 16
                    or inp["Type"] == "GeneralCatalog"
                    and maximum == 1
                    and catalog is not None
                )
            )
            fields.append(
                AssetField(
                    path=path,
                    label=label,
                    input_type=inp["Type"],
                    required=bool(required) and minimum > 0,
                    minimum=minimum,
                    maximum=maximum,
                    supported=supported,
                    catalog_class=catalog,
                    searchable=None if searchable is None else bool(searchable),
                    max_length=min(length or 2000, 2000),
                )
            )
            if sub is not None:
                visit(
                    sub, path, simple_parent and inp["Type"] == "Dummy" and maximum == 1, depth + 1
                )

    definition = raw.get("Definition")
    visit(definition)
    return AssetSchema(
        class_id=class_id,
        definition_id=raw["DefinitionID"],
        definition_version=raw["Version"],
        fingerprint=fingerprint(definition),
        fields=fields,
    )


def writable_contacts(schema: AssetSchema, policies: dict) -> AssetSchema:
    """Writer-only view: mark explicitly profiled single Contact leaves as supported (D2b).

    Readers, identification and reconciliation never call this, so their Contact fields stay
    unsupported. Only leaves with CountMax ≤ 25, without children, under single Dummy groups.
    """
    paths = set(policies.get(str(schema.class_id), {}))
    if not paths:
        return schema
    fields = {f.path: f for f in schema.fields}
    updated = []
    for f in schema.fields:
        parts = f.path.split(".")
        if (
            f.path in paths
            and f.input_type == "Contact"
            and f.maximum <= 25
            and not any(other.startswith(f.path + ".") for other in fields)
            and all(
                fields[".".join(parts[:i])].input_type == "Dummy"
                and fields[".".join(parts[:i])].maximum == 1
                for i in range(1, len(parts))
            )
        ):
            f = f.model_copy(update={"supported": True})
        updated.append(f)
    return schema.model_copy(update={"fields": updated})


def validate_paths(schema: AssetSchema, paths: tuple[str, ...]) -> dict[str, AssetField]:
    fields = {f.path: f for f in schema.fields}
    if not paths or any(path not in fields or not fields[path].supported for path in paths):
        raise KixError("Configured asset fields are missing or unsupported in this definition.")
    return {path: fields[path] for path in paths}


def validate_value(field: AssetField, value: object) -> str | list[str]:
    if field.input_type == "Contact":
        if field.maximum > 1:
            if not isinstance(value, list) or len(value) > field.maximum:
                raise KixError("Asset contact field has an invalid value count.")
            if field.required and len(value) < max(field.minimum, 1):
                raise KixError("Asset contact field has an invalid value count.")
            ids = contact_ids(value)
            if len(set(ids)) != len(ids):
                raise KixError("Asset contact field contains duplicate contact IDs.")
            return value
        if value == "" and not field.required:
            return value
        contact_id(value)
        return value
    if field.input_type == "GeneralCatalog":
        if value == "" and not field.required:
            return value
        choice_id(value)
        return value
    multi = field.maximum > 1
    values = value if multi else [value]
    if (
        not isinstance(values, list)
        or len(values) > field.maximum
        or (field.required and len(values) < field.minimum)
    ):
        raise KixError("Asset field has an invalid value count.")
    for item in values:
        if (
            not isinstance(item, str)
            or len(item) > field.max_length
            or (field.required and not item.strip())
        ):
            raise KixError("Asset field requires bounded non-empty text.")
        if any(
            not char.isprintable() and not (field.input_type == "TextArea" and char in "\n\t")
            for char in item
        ):
            raise KixError("Asset field contains unsupported control characters.")
        if item and field.input_type in ("Date", "DateTime"):
            fmt = "%Y-%m-%d" if field.input_type == "Date" else "%Y-%m-%d %H:%M:%S"
            try:
                parsed = datetime.strptime(item, fmt)
                if parsed.strftime(fmt) != item:
                    raise ValueError
            except ValueError:
                raise KixError(
                    "Invalid asset date; use KIX server date/time without timezone."
                ) from None
    return value


def selected_attributes(data: dict, schema: AssetSchema, paths: tuple[str, ...]) -> dict:
    result = {}
    for path, field in validate_paths(schema, paths).items():
        value = data
        for key in path.split("."):
            if not isinstance(value, dict):
                raise KixError("Asset attribute hierarchy is not supported.")
            value = value.get(key)
            if value is None:
                break
        result[path] = None if value is None else validate_value(field, value)
    return result


def flat_data(data: dict, schema: AssetSchema) -> dict:
    fields = {f.path: f for f in schema.fields}
    result = {}

    def walk(obj, prefix=""):
        if not isinstance(obj, dict):
            raise KixError("Existing asset data cannot be preserved safely.")
        for key, value in obj.items():
            if prefix and key == prefix.split(".")[-1] and value in (None, ""):
                continue  # inert Dummy section content returned by KIX
            path = prefix + "." + key if prefix else key
            field = fields.get(path)
            if field is None:
                raise KixError("Existing asset data contains undefined fields.")
            if field.input_type == "Dummy" and field.maximum == 1:
                if value not in (None, ""):
                    walk(value, path)
            elif field.supported:
                normalized = ([] if field.maximum > 1 else "") if value is None else value
                normalized = validate_value(field, normalized)
                if normalized not in ("", []):
                    result[path] = normalized
            elif value not in (None, "", [], {}):
                raise KixError("Non-empty complex asset data prevents a safe update.")

    walk(data)
    return result


def build_data(values: dict, schema: AssetSchema) -> dict:
    fields = {f.path: f for f in schema.fields}
    for f in schema.fields:
        parts = f.path.split(".")
        active = all(
            fields[".".join(parts[:i])].input_type == "Dummy"
            and fields[".".join(parts[:i])].maximum == 1
            for i in range(1, len(parts))
        )
        if (
            active
            and f.required
            and not f.supported
            and not (f.input_type == "Dummy" and f.maximum == 1)
        ):
            raise KixError("Class requires an unsupported field; creation/update is blocked.")
        if f.required and f.supported and f.path not in values:
            raise KixError("Required simple asset field is missing.")
    data = {}
    for path, value in values.items():
        field = fields.get(path)
        if field is None or not field.supported:
            raise KixError("Unsupported asset field in proposed data.")
        validate_value(field, value)
        obj = data
        parts = path.split(".")
        for key in parts[:-1]:
            obj = obj.setdefault(key, {})
        obj[parts[-1]] = value
    return data


def equivalent_data(expected, observed, schema):
    if expected.keys() != observed.keys():
        return False
    fields = {f.path: f for f in schema.fields}

    def same(path, value):
        kind = fields[path].input_type
        if kind == "GeneralCatalog":
            return choice_id(value) == choice_id(observed[path])
        if kind == "Contact":
            return contact_ids(value) == contact_ids(observed[path])
        return value == observed[path]

    return all(same(path, value) for path, value in expected.items())
