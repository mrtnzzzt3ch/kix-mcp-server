"""D2b: bind every non-empty Contact value (new and preserved) to allowlist and ValidID 1."""

import asyncio

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.models.asset_contact_writes import (
    ContactDisplay,
    ContactError,
    ContactGuard,
    contact_display,
    contact_id,
    contact_ids,
    contact_valid,
)
from kix_mcp_server.models.asset_schema import fingerprint, flat_data

CONTACT_BUDGET = 30


def policy_hash(config):
    return fingerprint(
        {
            cls: {path: policy.model_dump(mode="json") for path, policy in fields.items()}
            for cls, fields in config.asset_contact_fields.items()
        }
    )


def check_policy(guard, config):
    if guard is not None and guard.policy_sha256 != policy_hash(config):
        raise ContactError("Asset contact policy changed since preview.")


async def _before(client, value, cache):
    if value in (None, "", []):
        return [ContactDisplay(status="missing")]
    displays = []
    for item in value if isinstance(value, list) else [value]:
        displays.append(await _before_one(client, item, cache))
    return displays


async def _before_one(client, value, cache):
    try:
        ref_id = contact_id(value)
    except ContactError:
        return ContactDisplay(status="invalid")
    if ref_id in cache:
        return contact_display(cache[ref_id])
    try:
        return contact_display(await client.get_contact_ref(ref_id))
    except KixHTTPError as error:
        if error.status_code not in (403, 404):
            raise
        return ContactDisplay(contact_id=ref_id, status="unavailable")


async def bind_contacts(client, config, schema, payload, old, selected):
    values = flat_data(payload.Data, schema)
    fields = {f.path for f in schema.fields if f.input_type == "Contact" and f.supported}
    paths = [path for path in values if path in fields and values[path] not in ("", [])]
    if not paths:
        return None
    if len(paths) > 20:
        raise ContactError("Asset payload exceeds the twenty contact-field limit.")
    ids = {path: contact_ids(values[path]) for path in paths}
    if sum(len(v) for v in ids.values()) > 40:
        raise ContactError("Asset payload exceeds the forty contact-reference limit.")
    policies = config.asset_contact_fields.get(str(schema.class_id), {})
    for path in paths:
        policy = policies.get(path)
        if policy is None or not set(ids[path]) <= set(policy.contact_ids):
            raise ContactError("Contact reference is not approved in the local contact policy.")
    try:
        async with asyncio.timeout(CONTACT_BUDGET):
            after, before, cache = {}, {}, {}
            for path in paths:
                refs = []
                for ref_id in ids[path]:
                    if ref_id not in cache:
                        try:
                            cache[ref_id] = await client.get_contact_ref(ref_id)
                        except KixHTTPError as error:
                            if error.status_code in (403, 404):
                                raise ContactError(
                                    "Contact reference is not readable for the writer."
                                ) from None
                            raise
                    if not contact_valid(cache[ref_id]):
                        raise ContactError("Payload contains an invalid contact reference.")
                    refs.append(cache[ref_id])
                after[path] = refs
                if path in selected:
                    previous = old.get(path)
                    try:
                        unchanged = contact_ids(previous) == ids[path]
                    except ContactError:
                        unchanged = False
                    if unchanged:
                        continue
                    before[path] = await _before(client, previous, cache)
            if await client.get_schema(schema.class_id) != schema:
                raise ContactError("Asset schema changed during contact validation.")
    except TimeoutError:
        raise KixError("Contact validation exceeded its cooperative time budget.") from None
    return ContactGuard(policy_sha256=policy_hash(config), after=after, before=before)


def same_guard(expected, observed):
    if expected != observed:
        raise ContactError("Contact reference metadata changed since preview.")


def preview_changes(proposal):
    guard = proposal.contact_guard
    if guard is None:
        return {}
    return {
        path: {
            "before": [
                item.model_dump()
                for item in guard.before.get(path, [ContactDisplay(status="missing")])
            ],
            "after": [contact_display(ref).model_dump() for ref in refs],
        }
        for path, refs in guard.after.items()
        if path in proposal.changes
    }
