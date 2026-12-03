"""Bound catalog reads only; no preferences/includes or arbitrary MCP catalog argument."""

import json

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.asset_choices import (
    ChoiceError,
    ChoiceItem,
    catalog_name,
    choice_id,
    choice_valid,
)

FIELDS = ",".join("GeneralCatalogItem." + key for key in ("ItemID", "Class", "Name", "ValidID"))


def parse_item(raw):
    try:
        return ChoiceItem(
            item_id=raw["ItemID"],
            catalog_class=raw["Class"],
            name=raw["Name"],
            valid_id=raw["ValidID"],
        )
    except (KeyError, ValueError, TypeError):
        raise KixError("KIX returned invalid catalog item metadata.") from None


class ChoiceCatalogMixin:
    async def get_choice(self, item_id: int, expected_class: str) -> ChoiceItem:
        item_id = choice_id(item_id)
        catalog_name(expected_class)
        data = await request_json(
            self._http,
            "GET",
            f"system/generalcatalog/{item_id}",
            headers=self._headers(),
            params={"fields": FIELDS},
        )
        item = parse_item(data.get("GeneralCatalogItem"))
        if item.item_id != item_id:
            raise KixError("KIX returned a different catalog item ID.")
        if item.catalog_class != expected_class:
            raise ChoiceError("Selection belongs to a different catalog class.")
        return item

    async def list_choices(self, expected_class: str, *, limit=10, offset=0):
        catalog_name(expected_class)
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or offset < 0:
            raise KixError("Expected choice limit1..100 and offset>=0.")
        search = {
            "GeneralCatalogItem": {
                "AND": [
                    {"Field": "Class", "Operator": "EQ", "Value": expected_class},
                    {"Field": "ValidID", "Operator": "EQ", "Type": "NUMERIC", "Value": 1},
                ]
            }
        }
        data = await request_json(
            self._http,
            "GET",
            "system/generalcatalog",
            headers=self._headers(),
            params=dict(
                fields=FIELDS,
                limit=limit,
                offset=offset,
                sort="GeneralCatalogItem.ItemID:numeric",
                search=json.dumps(search),
            ),
        )
        raw = data.get("GeneralCatalogItem")
        if not isinstance(raw, list) or len(raw) > limit:
            raise KixError("Invalid catalog choice page.")
        items = [parse_item(row) for row in raw]
        if any(i.catalog_class != expected_class or not choice_valid(i) for i in items):
            raise KixError("Choice page contains foreign or invalid entries.")
        ids = [i.item_id for i in items]
        if ids != sorted(set(ids)):
            raise KixError("Choice page contains duplicate or unsorted IDs.")
        return items
