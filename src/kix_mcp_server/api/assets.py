"""Fixed CMDB GETs reusing the bounded transport and short-lived reader session."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.models.assets import AssetCollection, AssetDetails, AssetPage, AssetSearch

ASSET_FIELDS = ",".join(
    "ConfigItem." + key
    for key in (
        "ConfigItemID",
        "Number",
        "Name",
        "ClassID",
        "Class",
        "CurDeplStateID",
        "CurDeplState",
        "CurInciStateID",
        "CurInciState",
    )
)
ASSET_DETAIL_FIELDS = (
    ASSET_FIELDS + ",ConfigItem.LastVersionID,ConfigItem.CreateTime,ConfigItem.ChangeTime"
)


class AssetClient(SessionClient):
    async def list_assets(self, *, limit: int = 10, offset: int = 0) -> AssetPage:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or offset < 0:
            raise KixError("Expected limit 1..100 and a non-negative integer offset.")
        return await self._asset_page(limit=limit, offset=offset)

    async def search_assets(self, search: AssetSearch) -> AssetPage:
        return await self._asset_page(
            limit=search.limit,
            offset=search.offset,
            search=json.dumps(search.to_search(), separators=(",", ":")),
        )

    async def _asset_page(self, *, limit: int, offset: int, search: str | None = None) -> AssetPage:
        params = {
            "limit": limit,
            "offset": offset,
            "fields": ASSET_FIELDS,
            "sort": "ConfigItem.ConfigItemID:numeric",
        }
        if search is not None:
            params["search"] = search
        data = await request_json(
            self._http, "GET", "cmdb/configitems", headers=self._headers(), params=params
        )
        try:
            assets = AssetCollection.model_validate(data).assets
        except ValidationError:
            raise KixError("KIX returned an invalid asset list.") from None
        if len(assets) > limit:
            raise KixError("KIX returned more assets than requested.")
        ids = [item.asset_id for item in assets]
        if ids != sorted(set(ids)):
            raise KixError("KIX returned duplicate or unsorted asset IDs.")
        return AssetPage(assets=assets, count=len(assets), limit=limit, offset=offset)

    async def get_asset(self, asset_id: int) -> AssetDetails:
        if type(asset_id) is not int or asset_id < 1:
            raise KixError("Expected a positive integer asset ID.")
        data = await request_json(
            self._http,
            "GET",
            f"cmdb/configitems/{asset_id}",
            headers=self._headers(),
            params={"fields": ASSET_DETAIL_FIELDS},
        )
        try:
            asset = AssetDetails.model_validate(data.get("ConfigItem"))
        except ValidationError:
            raise KixError("KIX returned an invalid asset.") from None
        if asset.asset_id != asset_id:
            raise KixError("KIX returned a different asset ID.")
        return asset
