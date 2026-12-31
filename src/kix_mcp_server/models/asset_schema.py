"""Bounded schema descriptors, selected projections and loss-averse simple-field round trips."""

import hashlib
import json
import re
from datetime import datetime

from pydantic import Field

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_choices import catalog_name, choice_id
from kix_mcp_server.models.asset_contact_writes import contact_id, contact_ids
from kix_mcp_server.models.asset_references import reference_id, reference_ids
from kix_mcp_server.models.base import StrictModel

SIMPLE = {"Text", "TextArea", "Date", "DateTime"}
# Stored object IDs: normalizer for one value, for all values, and the word used in messages.
REFERENCES = {
    "Contact": (contact_id, contact_ids, "contact"),
    "CIClassReference": (reference_id, reference_ids, "reference"),
}
PATH = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}(?:\.[A-Za-z][A-Za-z0-9_]{0,63}){0,3}")
# Write policies may name one row of a valued group: SectionNetwork.NIC#1.IPAddress.
ROW = re.compile(r"(?P<group>[A-Za-z0-9_.]+)#(?P<row>[1-9])(?:\.(?P<child>[A-Za-z0-9_]+))?")


def write_path(value: str) -> bool:
    match = ROW.fullmatch(value)
    if match is None:
        return PATH.fullmatch(value) is not None
    return PATH.fullmatch(value.replace("#" + match["row"], "")) is not None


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
    # CIClassReference only: names from the definition, omitted for every other field.
    reference_classes: list[str] | None = Field(
        default=None, max_length=50, exclude_if=lambda value: value is None
    )
    reference_link_type: str | None = Field(default=None, exclude_if=lambda value: value is None)
    reference_reverse: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    # Writer view of valued groups only: the entry is required as soon as its row is used.
    row_required: bool | None = Field(default=None, exclude_if=lambda value: value is None)
    group_maximum: int | None = Field(default=None, exclude_if=lambda value: value is None)


class AssetSchema(StrictModel):
    class_id: int = Field(gt=0)
    definition_id: int = Field(gt=0)
    definition_version: int = Field(gt=0)
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    fields: list[AssetField] = Field(max_length=100)


def _text_length(value):
    """Perl definitions may carry the limit as number, numeric string, empty or undef."""
    if value is None or value == "":
        return 0
    if type(value) is str and re.fullmatch(r"[0-9]{1,6}", value, re.ASCII):
        return int(value)
    if type(value) is not int or value < 0:
        raise KixError("Invalid asset text length constraint.")
    return value


def _reference(inp):
    names = inp.get("ReferencedCIClassName")
    names = [names] if isinstance(names, str) else names
    link_type = inp.get("ReferencedCIClassLinkType")
    reverse = inp.get("ReferencedCIClassLinkDirection")
    if (
        names is not None
        and (
            not isinstance(names, list)
            or len(names) > 50
            or any(not isinstance(name, str) or len(name) > 256 for name in names)
        )
        or link_type is not None
        and (not isinstance(link_type, str) or len(link_type) > 256)
        or reverse is not None
        and not isinstance(reverse, str)
    ):
        raise KixError("Invalid asset reference descriptor.")
    return dict(
        reference_classes=[name for name in names if name] or None if names else None,
        reference_link_type=link_type or None,
        reference_reverse=reverse == "Reverse",
    )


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
            length = _text_length(inp.get("MaxLength"))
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
                    **(_reference(inp) if inp["Type"] == "CIClassReference" else {}),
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


def writable_groups(schema: AssetSchema, paths: tuple[str, ...]) -> AssetSchema:
    """Writer-only view: unfold profiled valued groups into numbered single rows.

    KIX stores an attribute with Sub entries as one hash (CountMax 1) or a list of hashes whose
    own value sits under the attribute's key. Unfolded, every entry is an ordinary leaf and the
    existing value, catalog, contact and reference checks apply unchanged. Unprofiled groups
    stay unsupported; rows beyond the highest profiled number still block an update.
    """
    rows = {}
    for path in paths:
        match = ROW.fullmatch(path)
        if match is not None:
            rows[match["group"]] = max(rows.get(match["group"], 0), int(match["row"]))
    if not rows:
        return schema
    fields = {f.path: f for f in schema.fields}
    updated = []
    for f in schema.fields:
        group = f.path.rpartition(".")[0]
        if group in rows and _is_group(fields, group, rows[group]):
            continue
        if f.path not in rows or not _is_group(fields, f.path, rows[f.path]):
            updated.append(f)
            continue
        children = [c for c in schema.fields if c.path.startswith(f.path + ".")]
        for number in range(1, rows[f.path] + 1):
            row = f"{f.path}#{number}"
            updated.append(
                f.model_copy(
                    update=dict(
                        path=row,
                        required=f.required and number <= f.minimum,
                        minimum=min(f.minimum, 1),
                        maximum=1,
                        supported=True,
                        row_required=True,
                        group_maximum=f.maximum,
                    )
                )
            )
            for child in children:
                simple = child.input_type in SIMPLE
                updated.append(
                    child.model_copy(
                        update=dict(
                            path=row + child.path.removeprefix(f.path),
                            required=False,
                            maximum=min(child.maximum, 16) if simple else child.maximum,
                            supported=simple
                            or child.input_type == "GeneralCatalog"
                            and child.maximum == 1
                            and child.catalog_class is not None,
                            row_required=child.required,
                        )
                    )
                )
    return schema.model_copy(update={"fields": updated})


def _is_group(fields, path, rows):
    """Text attribute with plain entries below single Dummy sections; nothing nested deeper."""
    field = fields.get(path)
    children = [p for p in fields if p.startswith(path + ".")]
    parts = path.split(".")
    return (
        field is not None
        and field.input_type in SIMPLE
        and rows <= field.maximum
        and bool(children)
        and all("." not in child.removeprefix(path + ".") for child in children)
        and all(
            fields[".".join(parts[:i])].input_type == "Dummy"
            and fields[".".join(parts[:i])].maximum == 1
            for i in range(1, len(parts))
        )
    )


def row_problem(values: dict, schema: AssetSchema) -> tuple[str, str] | None:
    """Used rows need their required entries and consecutive numbers; KIX stores a plain list."""
    used = {}
    for path, value in values.items():
        match = ROW.fullmatch(path)
        if match is not None and value not in ("", []):
            used.setdefault(match["group"], set()).add(int(match["row"]))
    for group, numbers in used.items():
        if numbers != set(range(1, len(numbers) + 1)):
            return f"{group}#1", "Group rows must be filled without gaps, starting at row 1."
    for f in schema.fields:
        match = ROW.fullmatch(f.path)
        if (
            match is not None
            and f.row_required
            and int(match["row"]) in used.get(match["group"], ())
            and values.get(f.path) in (None, "", [])
        ):
            return f.path, "A used group row requires this entry."
    return None


def writable_contacts(schema: AssetSchema, policies: dict) -> AssetSchema:
    return _writable(schema, policies, "Contact")


def writable_references(schema: AssetSchema, policies: dict) -> AssetSchema:
    return _writable(schema, policies, "CIClassReference")


def _writable(schema: AssetSchema, policies: dict, input_type: str) -> AssetSchema:
    """Writer-only view: mark explicitly profiled object references as supported.

    Readers, identification and reconciliation never call this, so these fields stay
    unsupported there. Only leaves with CountMax ≤ 25, without children, under single Dummy groups.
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
            and f.input_type == input_type
            and f.maximum <= 25
            and not any(other.startswith(f.path + ".") for other in fields)
            and all(
                "#" in parts[i - 1]
                or fields[".".join(parts[:i])].input_type == "Dummy"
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
    if field.input_type in REFERENCES:
        single, multiple, word = REFERENCES[field.input_type]
        if field.maximum > 1:
            if not isinstance(value, list) or len(value) > field.maximum:
                raise KixError(f"Asset {word} field has an invalid value count.")
            if field.required and len(value) < max(field.minimum, 1):
                raise KixError(f"Asset {word} field has an invalid value count.")
            ids = multiple(value)
            if len(set(ids)) != len(ids):
                raise KixError(f"Asset {word} field contains duplicate {word} IDs.")
            return value
        if value == "" and not field.required:
            return value
        single(value)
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

    def leaf(path, field, value):
        if field.supported:
            normalized = ([] if field.maximum > 1 else "") if value is None else value
            normalized = validate_value(field, normalized)
            if normalized not in ("", []):
                result[path] = normalized
        elif value not in (None, "", [], {}):
            raise KixError("Non-empty complex asset data prevents a safe update.")

    def unfold(path, value):
        number = 0
        for row in value if isinstance(value, list) else [value]:
            if not isinstance(row, dict):
                row = {path.split(".")[-1]: row}
            if all(item in (None, "", [], {}) for item in row.values()):
                continue
            number += 1
            for key, item in row.items():
                name = f"{path}#{number}"
                name += "" if key == path.split(".")[-1] else "." + key
                if name not in fields:
                    raise KixError("Asset data has more group rows or entries than the policy.")
                leaf(name, fields[name], item)

    def walk(obj, prefix=""):
        if not isinstance(obj, dict):
            raise KixError("Existing asset data cannot be preserved safely.")
        for key, value in obj.items():
            if prefix and key == prefix.split(".")[-1] and value in (None, ""):
                continue  # inert Dummy section content returned by KIX
            path = prefix + "." + key if prefix else key
            if f"{path}#1" in fields:
                unfold(path, value)
                continue
            field = fields.get(path)
            if field is None:
                raise KixError("Existing asset data contains undefined fields.")
            if field.input_type == "Dummy" and field.maximum == 1:
                if value not in (None, ""):
                    walk(value, path)
            else:
                leaf(path, field, value)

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
    problem = row_problem(values, schema)
    if problem is not None:
        raise KixError(problem[1])
    data = {}
    groups = {}
    for path, value in sorted(values.items(), key=lambda item: ROW.fullmatch(item[0]) is not None):
        field = fields.get(path)
        if field is None or not field.supported:
            raise KixError("Unsupported asset field in proposed data.")
        validate_value(field, value)
        match = ROW.fullmatch(path)
        if match is not None:
            own = match["group"].split(".")[-1]
            rows = groups.setdefault(match["group"], {})
            if value not in ("", []):
                rows.setdefault(int(match["row"]), {})[match["child"] or own] = value
            continue
        obj = data
        parts = path.split(".")
        for key in parts[:-1]:
            obj = obj.setdefault(key, {})
        obj[parts[-1]] = value
    for group, rows in groups.items():
        if not rows:
            continue  # cleared completely; row_problem allows clearing only from the end
        parts = group.split(".")
        obj = data
        for key in parts[:-1]:
            obj = obj.setdefault(key, {})
        entries = [rows[number] for number in sorted(rows)]
        single = fields[f"{group}#1"].group_maximum == 1
        obj[parts[-1]] = entries[0] if single else entries
    return data


def equivalent_data(expected, observed, schema):
    if expected.keys() != observed.keys():
        return False
    fields = {f.path: f for f in schema.fields}

    def same(path, value):
        kind = fields[path].input_type
        if kind == "GeneralCatalog":
            return choice_id(value) == choice_id(observed[path])
        if kind in REFERENCES:
            ids = REFERENCES[kind][1]
            return ids(value) == ids(observed[path])
        return value == observed[path]

    return all(same(path, value) for path, value in expected.items())
