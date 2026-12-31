"""Bind every non-empty asset reference (new and preserved) to allowed classes and live targets."""

import asyncio

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.models.asset_references import (
    AssetRef,
    AssetReferenceError,
    AutomaticLink,
    ReferenceDisplay,
    ReferenceGuard,
    reference_display,
    reference_id,
    reference_ids,
)
from kix_mcp_server.models.asset_schema import fingerprint, flat_data

REFERENCE_BUDGET = 30


def policy_hash(config):
    return fingerprint(
        {
            cls: {path: policy.model_dump(mode="json") for path, policy in fields.items()}
            for cls, fields in config.asset_reference_fields.items()
        }
    )


def check_policy(guard, config):
    if guard is not None and guard.policy_sha256 != policy_hash(config):
        raise AssetReferenceError("Asset reference policy changed since preview.")


async def _load(client, asset_id, cache):
    if asset_id not in cache:
        asset = await client.get_asset(asset_id)
        cache[asset_id] = AssetRef(
            asset_id=asset.asset_id,
            class_id=asset.class_id,
            class_name=asset.class_name,
            number=asset.asset_number,
            name=asset.name,
        )
    return cache[asset_id]


async def _before(client, value, cache):
    if value in (None, "", []):
        return [ReferenceDisplay(status="missing")]
    displays = []
    for item in value if isinstance(value, list) else [value]:
        try:
            asset_id = reference_id(item)
        except AssetReferenceError:
            displays.append(ReferenceDisplay(status="invalid"))
            continue
        try:
            displays.append(reference_display(await _load(client, asset_id, cache)))
        except KixHTTPError as error:
            if error.status_code not in (403, 404):
                raise
            displays.append(ReferenceDisplay(asset_id=asset_id, status="unavailable"))
    return displays


async def _target(client, field, policy, asset_id, own_id, cache):
    if asset_id == own_id:
        raise AssetReferenceError("An asset must not reference itself.")
    try:
        ref = await _load(client, asset_id, cache)
    except KixHTTPError as error:
        if error.status_code in (403, 404):
            raise AssetReferenceError("Referenced asset is not readable for the writer.") from None
        raise
    if ref.class_id not in policy.class_ids:
        raise AssetReferenceError("Referenced asset class is not approved in the local policy.")
    if field.reference_classes is not None and ref.class_name not in field.reference_classes:
        raise AssetReferenceError("Referenced asset class does not match the class definition.")
    return ref


async def bind_references(client, config, schema, payload, old, selected, own_id=None):
    values = flat_data(payload.Data, schema)
    fields = {f.path: f for f in schema.fields if f.input_type == "CIClassReference"}
    paths = [path for path in values if path in fields]
    if not paths:
        return None
    if len(paths) > 20:
        raise AssetReferenceError("Asset payload exceeds the twenty reference-field limit.")
    ids = {path: reference_ids(values[path]) for path in paths}
    if sum(len(v) for v in ids.values()) > 40:
        raise AssetReferenceError("Asset payload exceeds the forty asset-reference limit.")
    # Paths are supported only through this policy, so every one of them has an entry.
    policies = config.asset_reference_fields[str(schema.class_id)]
    after, before, links, cache = {}, {}, {}, {}
    try:
        async with asyncio.timeout(REFERENCE_BUDGET):
            for path in paths:
                field = fields[path]
                after[path] = [
                    await _target(client, field, policies[path], item, own_id, cache)
                    for item in ids[path]
                ]
                links[path] = AutomaticLink(
                    link_type=field.reference_link_type,
                    direction="from_reference" if field.reference_reverse else "to_reference",
                )
                if path in selected and values[path] != old.get(path):
                    before[path] = await _before(client, old.get(path), cache)
            if await client.get_schema(schema.class_id) != schema:
                raise AssetReferenceError("Asset schema changed during reference validation.")
    except TimeoutError:
        raise KixError("Reference validation exceeded its cooperative time budget.") from None
    return ReferenceGuard(
        policy_sha256=policy_hash(config), after=after, before=before, automatic_links=links
    )


def same_guard(expected, observed):
    if expected != observed:
        raise AssetReferenceError("Referenced assets changed since preview.")


def preview_changes(proposal):
    guard = proposal.reference_guard
    if guard is None:
        return {}
    return {
        path: {
            "before": [item.model_dump() for item in guard.before[path]],
            "after": [reference_display(ref).model_dump() for ref in refs],
            "automatic_link": guard.automatic_links[path].model_dump(),
        }
        for path, refs in guard.after.items()
        if path in proposal.changes
    }
