"""Fixed class/status catalog GETs, no includes or arbitrary catalog queries."""

import json

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.models.asset_catalogs import AssetCatalogEntry, AssetCatalogPage

CATALOGS = {
    "classes": None,
    "deployment": "ITSM::ConfigItem::DeploymentState",
    "incident": "ITSM::Core::IncidentState",
}


class AssetCatalogClient(SessionClient):
    async def list_catalog(self, kind: str, *, limit=10, offset=0) -> AssetCatalogPage:
        if (
            kind not in CATALOGS
            or type(limit) is not int
            or not 1 <= limit <= 100
            or type(offset) is not int
            or offset < 0
        ):
            raise KixError("Expected a fixed asset catalog, limit 1..100 and offset >=0.")
        cls = CATALOGS[kind]
        envelope = "GeneralCatalogItem" if cls else "ConfigItemClass"
        id_field = "ItemID" if cls else "ID"
        params = dict(
            limit=limit,
            offset=offset,
            fields=",".join(f"{envelope}.{key}" for key in (id_field, "Name", "ValidID")),
            sort=f"{envelope}.{id_field}:numeric",
        )
        if cls:
            params["fields"] += ",GeneralCatalogItem.Class"
            params["search"] = json.dumps(
                {envelope: {"AND": [{"Field": "Class", "Operator": "EQ", "Value": cls}]}},
                separators=(",", ":"),
            )
        data = await request_json(
            self._http,
            "GET",
            "system/generalcatalog" if cls else "system/cmdb/classes",
            headers=self._headers(),
            params=params,
        )
        try:
            items = data[envelope]
            if not isinstance(items, list) or len(items) > limit:
                raise ValueError
            entries = []
            for item in items:
                if not isinstance(item, dict) or cls and item.get("Class") != cls:
                    raise ValueError
                entries.append(AssetCatalogEntry.model_validate(dict(item, ID=item.get(id_field))))
            ids = [entry.id for entry in entries]
            if ids != sorted(set(ids)):
                raise ValueError
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or mismatched asset catalog page.") from None
        return AssetCatalogPage(entries=entries, count=len(entries), limit=limit, offset=offset)
