"""Fixed current-version identifier searches with separately authorized value readback."""

import asyncio
import json

from kix_mcp_server.api.asset_details import AssetDetailClient
from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.models.asset_identity import (
    AssetIdentityReport,
    AssetIdentityRequest,
    IdentityCandidate,
    IdentityComparison,
    IdentitySearch,
    identity_outcome,
)
from kix_mcp_server.models.asset_schema import selected_attributes, validate_paths, validate_value

IDENTITY_BUDGET = 30
PAGE_LIMIT = 5
CANDIDATE_LIMIT = 10


class AssetIdentityClient(AssetDetailClient):
    async def identify(self, request: AssetIdentityRequest) -> AssetIdentityReport:
        # Revalidate direct callers; public tool checks local authorization before auth.
        request = AssetIdentityRequest.model_validate(request.model_dump())
        try:
            async with asyncio.timeout(IDENTITY_BUDGET):
                return await self._identify(request)
        except TimeoutError:
            raise KixError("Asset identity probe exceeded its cooperative time budget.") from None

    async def _identify(self, request):
        schema = await self.get_schema(request.class_id)
        paths = tuple(request.identifiers)
        if paths:
            fields = validate_paths(schema, paths)
            if any(
                not field.searchable or field.input_type != "Text" or field.maximum != 1
                for field in fields.values()
            ):
                raise KixError("Identity fields must be searchable supported single text values.")
            for path, value in request.identifiers.items():
                validate_value(fields[path], value)
        terms = request.terms()
        searches = []
        ids = set()
        for path, value in terms.items():
            search = {
                "ConfigItem": {
                    "AND": [
                        {
                            "Field": "ClassID",
                            "Operator": "EQ",
                            "Type": "NUMERIC",
                            "Value": request.class_id,
                        },
                        {
                            "Field": "Number"
                            if path == "@number"
                            else "CurrentVersion.Data." + path,
                            "Operator": "EQ",
                            "Value": value,
                        },
                    ]
                }
            }
            page = await self._asset_page(limit=PAGE_LIMIT, offset=0, search=json.dumps(search))
            if any(a.class_id != request.class_id for a in page.assets):
                raise KixError("Identity search returned a different asset class.")
            found = [a.asset_id for a in page.assets]
            searches.append(
                IdentitySearch(
                    path=path, candidate_ids=found, page_limit_reached=len(found) == PAGE_LIMIT
                )
            )
            ids.update(found)
        bounded = len(ids) > CANDIDATE_LIMIT
        candidates = []
        for asset_id in sorted(ids)[:CANDIDATE_LIMIT]:
            candidates.append(await self._candidate(request, schema, asset_id))
        final_schema = await self.get_schema(request.class_id)
        if final_schema != schema:
            raise KixError("Asset class definition changed during identity search.")
        incomplete = (
            bounded
            or any(s.page_limit_reached for s in searches)
            or any(c.status != "verified" for c in candidates)
        )
        return AssetIdentityReport(
            class_id=request.class_id,
            status=identity_outcome(candidates, terms, incomplete),
            checks_complete=not incomplete,
            searches=searches,
            candidates=candidates,
            candidate_limit_reached=bounded,
        )

    async def _candidate(self, request, schema, asset_id):
        try:
            asset = await self.get_asset(asset_id)
            if asset.class_id != request.class_id:
                raise KixError("Identity candidate belongs to a different class.")
            values = {}
            if request.identifiers:
                if not asset.last_version_id:
                    return IdentityCandidate(asset_id=asset_id, status="not_checked")
                version, version_schema = await self.get_version(
                    asset_id, asset.last_version_id, request.class_id
                )
                if version_schema != schema:
                    return IdentityCandidate(asset_id=asset_id, status="drift")
                values = selected_attributes(version["Data"], schema, tuple(request.identifiers))
            final = await self.get_asset(asset_id)
            if final != asset:
                return IdentityCandidate(asset_id=asset_id, status="drift")
        except KixHTTPError as error:
            if error.status_code not in (403, 404):
                raise
            return IdentityCandidate(asset_id=asset_id, status="unavailable")
        if request.asset_number is not None:
            values["@number"] = asset.asset_number
        comparisons = {}
        for path, expected in request.terms().items():
            value = values[path]
            comparisons[path] = IdentityComparison(
                status="missing"
                if value in (None, "")
                else "match"
                if value == expected
                else "mismatch",
                value=value,
            )
        return IdentityCandidate(
            asset_id=asset_id,
            asset_number=asset.asset_number,
            name=asset.name,
            status="verified",
            comparisons=comparisons,
            all_identifiers_match=all(c.status == "match" for c in comparisons.values()),
        )
