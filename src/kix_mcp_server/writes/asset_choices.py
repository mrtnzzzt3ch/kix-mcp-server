"""Bound catalog snapshots; shared by validation, preparation, execution and readback."""

import asyncio

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.models.asset_choices import (
    ChoiceDisplay,
    ChoiceError,
    ChoiceGuard,
    choice_id,
    choice_valid,
    display,
)
from kix_mcp_server.models.asset_schema import fingerprint, flat_data

CHOICE_BUDGET = 30


def policy_hash(config):
    return fingerprint(
        {
            cls: {path: policy.model_dump(mode="json") for path, policy in fields.items()}
            for cls, fields in config.asset_choice_fields.items()
        }
    )


def check_policy(guard, config):
    if guard is not None and guard.policy_sha256 != policy_hash(config):
        raise ChoiceError("Asset choice policy changed since preview.")


async def choice_display(client, item_id, catalog):
    if item_id in (None, ""):
        return ChoiceDisplay(status="missing")
    item_id = choice_id(item_id)
    try:
        return display(await client.get_choice(item_id, catalog))
    except ChoiceError:
        return ChoiceDisplay(item_id=item_id, status="invalid")
    except KixHTTPError as error:
        if error.status_code not in (403, 404):
            raise
        return ChoiceDisplay(item_id=item_id, status="unavailable")


async def bind_choices(client, config, schema, payload, old, selected):
    values = flat_data(payload.Data, schema)
    fields = {f.path: f for f in schema.fields if f.input_type == "GeneralCatalog"}
    paths = [path for path in values if path in fields]
    if not paths:
        return None
    if len(paths) > 20:
        raise ChoiceError("Asset payload exceeds the twenty catalog-field limit.")
    policies = config.asset_choice_fields.get(str(schema.class_id), {})
    for path in paths:
        policy = policies.get(path)
        if (
            policy is None
            or policy.catalog_class != fields[path].catalog_class
            or choice_id(values[path]) not in policy.item_ids
        ):
            raise ChoiceError("Payload selection is not approved in the bound catalog policy.")
    try:
        async with asyncio.timeout(CHOICE_BUDGET):
            after = {}
            cache = {}
            before = {}
            for path in paths:
                catalog = fields[path].catalog_class
                item_id = choice_id(values[path])
                if item_id not in cache:
                    cache[item_id] = await client.get_choice(item_id, catalog)
                item = cache[item_id]
                if item.catalog_class != catalog or not choice_valid(item):
                    raise ChoiceError("Payload contains an invalid catalog selection.")
                after[path] = item
                if path in selected:
                    previous = old.get(path)
                    if previous not in (None, "") and choice_id(previous) == item_id:
                        continue
                    previous_id = None if previous in (None, "") else choice_id(previous)
                    if previous_id in cache:
                        before[path] = (
                            display(cache[previous_id])
                            if cache[previous_id].catalog_class == catalog
                            else ChoiceDisplay(item_id=previous_id, status="invalid")
                        )
                    else:
                        before[path] = await choice_display(client, previous, catalog)
            if await client.get_schema(schema.class_id) != schema:
                raise ChoiceError("Asset schema changed during catalog validation.")
    except TimeoutError:
        raise KixError("Catalog validation exceeded its cooperative time budget.") from None
    return ChoiceGuard(policy_sha256=policy_hash(config), after=after, before=before)


def same_guard(expected, observed):
    if expected != observed:
        raise ChoiceError("Catalog selection metadata changed since preview.")


def preview_changes(proposal):
    guard = proposal.choice_guard
    if guard is None:
        return {}
    return {
        path: {
            "before": guard.before.get(path, ChoiceDisplay(status="missing")).model_dump(),
            "after": display(item).model_dump(),
        }
        for path, item in guard.after.items()
        if path in proposal.changes
    }
