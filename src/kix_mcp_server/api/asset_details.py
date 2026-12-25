"""Schema/version GETs; raw values stay internal and are never exposed directly by tools."""

from kix_mcp_server.api.asset_choices import ChoiceCatalogMixin
from kix_mcp_server.api.asset_contact_refs import ContactReferenceMixin
from kix_mcp_server.api.assets import AssetClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.asset_schema import (
    canonical,
    parse_schema,
    writable_contacts,
    writable_groups,
    writable_references,
)

DEFINITION_FIELDS = ",".join(
    "ConfigItemClassDefinition." + key
    for key in ("ClassID", "DefinitionID", "Version", "Definition")
)


class AssetDetailClient(AssetClient, ChoiceCatalogMixin, ContactReferenceMixin):
    def _writer_view(self, schema):
        policy = getattr(self._settings, "asset_fields", {}).get(str(schema.class_id), ())
        schema = writable_groups(schema, policy)
        schema = writable_contacts(schema, getattr(self._settings, "asset_contact_fields", {}))
        return writable_references(schema, getattr(self._settings, "asset_reference_fields", {}))

    async def get_schema(self, class_id: int):
        if type(class_id) is not int or class_id < 1:
            raise KixError("Expected a positive asset class ID.")
        raw = await request_json(
            self._http,
            "GET",
            f"system/cmdb/classes/{class_id}/definitions",
            headers=self._headers(),
            params={
                "limit": 100,
                "offset": 0,
                "fields": DEFINITION_FIELDS,
            },
        )
        items = raw.get("ConfigItemClassDefinition")
        if not isinstance(items, list) or not 1 <= len(items) < 100:
            raise KixError("Asset definition list is empty, truncated or invalid.")
        schemas = [parse_schema(item, class_id) for item in items]
        if len({s.definition_version for s in schemas}) != len(schemas) or len(
            {s.definition_id for s in schemas}
        ) != len(schemas):
            raise KixError("Asset definitions have ambiguous identifiers.")
        return self._writer_view(max(schemas, key=lambda s: s.definition_version))

    async def get_version(self, asset_id: int, version_id: int, class_id: int):
        if any(type(x) is not int or x < 1 for x in (asset_id, version_id, class_id)):
            raise KixError("Expected positive asset/version/class IDs.")
        raw = await request_json(
            self._http,
            "GET",
            f"cmdb/configitems/{asset_id}/versions/{version_id}",
            headers=self._headers(),
            params={
                "include": "Data,Definition",
                "fields": ",".join(
                    "ConfigItemVersion." + key
                    for key in (
                        "ConfigItemID",
                        "ClassID",
                        "VersionID",
                        "Name",
                        "DeplStateID",
                        "InciStateID",
                        "Data",
                        "Definition",
                    )
                )
                + ","
                + DEFINITION_FIELDS,
            },
        )
        v = raw.get("ConfigItemVersion")
        if not isinstance(v, dict) or any(
            not (
                type(v.get(k)) is int
                and v[k] == expected
                or k == "ConfigItemID"
                and type(v.get(k)) is str
                and v[k] == str(expected)
            )
            for k, expected in (
                ("ConfigItemID", asset_id),
                ("ClassID", class_id),
                ("VersionID", version_id),
            )
        ):
            raise KixError("Asset version identifiers do not match the target.")
        data = v.get("Data")
        if not isinstance(data, dict) or len(canonical(data).encode()) > 16000:
            raise KixError("Asset attribute data is invalid or exceeds the local limit.")
        schema = self._writer_view(parse_schema(v.get("Definition"), class_id))
        return v, schema

    async def create_asset(self, class_id, payload):
        if type(class_id) is not int or class_id < 1:
            raise KixError("Expected a positive asset class ID.")
        result = await request_json(
            self._http,
            "POST",
            "cmdb/configitems",
            expected=201,
            headers=self._headers(),
            json={"ConfigItem": {"ClassID": class_id, "Version": payload.model_dump(mode="json")}},
        )
        value = result.get("ConfigItemID")
        if type(value) is not int or value < 1:
            raise KixError("Asset creation result is uncertain: invalid asset ID.")
        return value

    async def update_asset(self, asset_id, payload):
        if type(asset_id) is not int or asset_id < 1:
            raise KixError("Expected a positive asset ID.")
        result = await request_json(
            self._http,
            "POST",
            f"cmdb/configitems/{asset_id}/versions",
            expected=(200, 201),
            headers=self._headers(),
            json={"ConfigItemVersion": payload.model_dump(mode="json")},
        )
        value = result.get("VersionID")
        if type(value) is not int or value < 1:
            raise KixError("Asset version result is uncertain: invalid version ID.")
        return value
