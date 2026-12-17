"""Single Contact attribute references: bound IDs only, no lookup and no raw invalid values."""

import re

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_schema import AssetSchema

CONTACT_ID = re.compile(r"[1-9][0-9]{0,9}")


def contact_reference(value: object) -> dict:
    """Classify a stored Contact value; existence/validity/visibility are not checked."""
    if value is None or value == "":
        return {"status": "empty", "contact_id": None}
    if (type(value) is int and 0 < value < 10**10) or (
        type(value) is str and value.isascii() and CONTACT_ID.fullmatch(value)
    ):
        return {"status": "set", "contact_id": int(value)}
    return {"status": "invalid", "contact_id": None}


def contact_references(data: dict, schema: AssetSchema, paths: tuple[str, ...]) -> dict:
    fields = {f.path: f for f in schema.fields}
    for path in paths:
        field = fields.get(path)
        parts = path.split(".")
        if (
            field is None
            or field.input_type != "Contact"
            or field.maximum != 1
            or any(other.startswith(path + ".") for other in fields)
            or any(
                fields[".".join(parts[:i])].input_type != "Dummy"
                or fields[".".join(parts[:i])].maximum != 1
                for i in range(1, len(parts))
            )
        ):
            raise KixError("Configured contact reference field is missing or unsupported.")
    result = {}
    for path in paths:
        value = data
        for key in path.split("."):
            if not isinstance(value, dict):
                raise KixError("Asset attribute hierarchy is not supported.")
            value = value.get(key)
            if value is None:
                break
        result[path] = contact_reference(value)
    return result
