"""D2b wired: Contact references written through the existing asset preview/approval flow."""

import copy
import json

import pytest
from fastmcp import Client
from test_asset_details import FIELDS
from test_asset_writes import asset_write, ids  # noqa: F401

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.models.asset_contact_writes import ContactRef
from kix_mcp_server.server import create_server
from kix_mcp_server.writes.asset_store import approve_asset_plan

OWNER = {"Key": "Owner", "Name": "Owner", "Input": {"Type": "Contact"}, "CountMax": 1}
POLICY = {"4": {"General.Owner": {"contact_ids": [5, 6]}}}


@pytest.fixture
def contacts(asset_write, monkeypatch):  # noqa: F811
    asset_write["definition"][0]["Sub"].append(copy.deepcopy(OWNER))
    asset_write["data"]["General"]["Owner"] = "5"
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": [*FIELDS, "General.Owner"]}))
    monkeypatch.setenv("KIX_WRITE_ASSET_CONTACT_FIELDS", json.dumps(POLICY))
    refs = {5: 1, 6: 1, 7: 1}
    calls = []

    async def get_contact_ref(self, contact_id):
        calls.append(contact_id)
        value = refs.get(contact_id, "404")
        if isinstance(value, str):
            raise KixHTTPError("KIX request failed.", int(value))
        return ContactRef(contact_id=contact_id, valid_id=value)

    from kix_mcp_server.api.asset_details import AssetDetailClient

    monkeypatch.setattr(AssetDetailClient, "get_contact_ref", get_contact_ref)
    asset_write["refs"], asset_write["contact_calls"] = refs, calls
    return asset_write


def owner(contact_id):
    return {"General.Owner": {"contact_id": contact_id}}


async def prepare(c, tool="kix_prepare_asset_update", **arguments):
    arguments = arguments or dict(asset_id=1, attributes=owner(6))
    return (await c.call_tool(tool, arguments)).structured_content


async def test_update_contact_preview_approve_execute_and_replay(contacts):
    async with Client(create_server()) as c:
        plan = await prepare(c)
        assert plan["changes"]["General.Owner"] == {"before": "5", "after": 6}
        assert plan["contact_changes"]["General.Owner"] == {
            "before": [{"contact_id": 5, "valid_id": 1, "status": "available"}],
            "after": [{"contact_id": 6, "valid_id": 1, "status": "available"}],
        }
        assert contacts["post_count"] == 0
        approve_asset_plan(**ids(plan))
        receipt = (await c.call_tool("kix_update_asset", ids(plan))).structured_content
        replay = (await c.call_tool("kix_update_asset", ids(plan))).structured_content
    posted = contacts["post_payload"]["ConfigItemVersion"]["Data"]["General"]
    assert posted["Owner"] == 6 and posted["Secret"] == "hidden-value"
    assert not receipt["replayed"] and replay["replayed"] and contacts["post_count"] == 1


async def test_create_with_contact_and_string_readback(contacts):
    def as_string():
        contacts["data"]["General"]["Owner"] = "6"

    contacts["on_schema"] = None
    args = dict(
        class_id=4,
        name="Synthetic created",
        deployment_state_id=16,
        incident_state_id=1,
        attributes={"General.Vendor": "New", "Warranty.FirstUsage": "2026-11-28", **owner(6)},
    )
    async with Client(create_server()) as c:
        plan = await prepare(c, "kix_prepare_asset", **args)
        assert plan["contact_changes"]["General.Owner"]["before"][0]["status"] == "missing"
        approve_asset_plan(**ids(plan))
        contacts["data_after"] = {}
        original = contacts["data"]
        contacts["after"] = {}
        receipt = (await c.call_tool("kix_create_asset", ids(plan))).structured_content
    assert receipt["asset_id"] == 2 and original is not None
    as_string()


async def test_preserved_contact_is_checked_on_unrelated_update(contacts):
    async with Client(create_server()) as c:
        plan = await prepare(c, asset_id=1, attributes={"General.Vendor": "Updated"})
        assert "contact_changes" not in plan and 5 in contacts["contact_calls"]
        contacts["refs"][5] = 2
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": {"General.Vendor": "Other"}},
            raise_on_error=False,
        )
        assert r.is_error and "invalid contact" in r.content[0].text
        contacts["refs"][5] = 1
        contacts["data"]["General"]["Owner"] = "9"
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": {"General.Vendor": "Other"}},
            raise_on_error=False,
        )
        assert r.is_error and "not approved" in r.content[0].text
    assert contacts["post_count"] == 0


@pytest.mark.parametrize(
    "change, text",
    [
        (lambda s: s.__setitem__(6, "404"), "not readable"),
        (lambda s: s.__setitem__(6, "403"), "not readable"),
        (lambda s: s.__setitem__(6, 0), "invalid contact"),
    ],
)
async def test_unusable_target_contacts_block_prepare(contacts, change, text):
    change(contacts["refs"])
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": owner(6)},
            raise_on_error=False,
        )
    assert r.is_error and text in r.content[0].text and contacts["post_count"] == 0


async def test_disallowed_contact_and_untyped_argument_rejected(contacts):
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": owner(7)},
            raise_on_error=False,
        )
        assert r.is_error and "not approved" in r.content[0].text
        report = (
            await c.call_tool(
                "kix_validate_asset_update",
                {"asset_id": 1, "attributes": {"General.Owner": "6"}},
            )
        ).structured_content
        assert report["issues"][0]["message"] == "A typed contact_id selection is required."
        report = (
            await c.call_tool("kix_validate_asset_update", {"asset_id": 1, "attributes": owner(7)})
        ).structured_content
        assert report["issues"][0]["code"] == "contact_blocked"
        report = (
            await c.call_tool("kix_validate_asset_update", {"asset_id": 1, "attributes": owner(6)})
        ).structured_content
        assert report["ready_for_prepare"] is True
    assert contacts["post_count"] == 0


async def test_drift_and_policy_change_block_before_post(contacts, monkeypatch):
    async with Client(create_server()) as c:
        plan = await prepare(c)
        approve_asset_plan(**ids(plan))
        contacts["refs"][6] = 2
        r = await c.call_tool("kix_update_asset", ids(plan), raise_on_error=False)
        assert r.is_error and contacts["post_count"] == 0
        contacts["refs"][6] = 1
        monkeypatch.setenv(
            "KIX_WRITE_ASSET_CONTACT_FIELDS",
            json.dumps({"4": {"General.Owner": {"contact_ids": [5, 6, 7]}}}),
        )
        r = await c.call_tool("kix_update_asset", ids(plan), raise_on_error=False)
        assert r.is_error and "policy changed" in r.content[0].text
    assert contacts["post_count"] == 0


async def test_auth_error_aborts_and_budget(contacts, monkeypatch):
    contacts["refs"][6] = "401"
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": owner(6)},
            raise_on_error=False,
        )
        assert r.is_error and "not readable" not in r.content[0].text
        contacts["refs"][6] = 1
        from kix_mcp_server.writes import asset_contacts

        monkeypatch.setattr(asset_contacts, "CONTACT_BUDGET", 0.01)
        from kix_mcp_server.api.asset_details import AssetDetailClient

        async def slow(self, contact_id):
            import asyncio

            await asyncio.sleep(1)

        monkeypatch.setattr(AssetDetailClient, "get_contact_ref", slow)
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": owner(6)},
            raise_on_error=False,
        )
        assert r.is_error and "time budget" in r.content[0].text


async def test_previous_value_displays(contacts):
    from kix_mcp_server.writes.asset_contacts import _before

    class Fake:
        async def get_contact_ref(self, contact_id):
            if contact_id == 8:
                raise KixHTTPError("KIX resource unavailable.", 404)
            if contact_id == 9:
                raise KixHTTPError("KIX authentication failed.", 401)
            return ContactRef(contact_id=contact_id, valid_id=2)

    fake = Fake()
    assert (await _before(fake, "", {}))[0].status == "missing"
    assert (await _before(fake, "x", {}))[0].status == "invalid"
    assert (await _before(fake, 8, {}))[0].status == "unavailable"
    assert (await _before(fake, 3, {}))[0].status == "invalid"
    cached = {4: ContactRef(contact_id=4, valid_id=1)}
    assert [d.status for d in await _before(fake, ["4", 3], cached)] == ["available", "invalid"]
    with pytest.raises(KixHTTPError):
        await _before(fake, 9, {})


async def test_schema_change_during_contact_check(contacts):
    seen = []

    def change():
        seen.append(1)
        if len(seen) == 2:
            contacts["definition"][0]["Name"] = "Changed"

    contacts["on_schema"] = change
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": owner(6)},
            raise_on_error=False,
        )
    assert r.is_error and contacts["post_count"] == 0


def test_contact_field_limit_and_guard_helpers():
    import asyncio

    from kix_mcp_server.models.asset_contact_writes import ContactError, ContactGuard
    from kix_mcp_server.models.asset_schema import AssetField, AssetSchema
    from kix_mcp_server.writes import asset_contacts

    fields = [
        AssetField(
            path=f"C{i}",
            label="c",
            input_type="Contact",
            required=False,
            minimum=0,
            maximum=1,
            supported=True,
        )
        for i in range(21)
    ]
    schema = AssetSchema(
        class_id=4, definition_id=1, definition_version=1, fingerprint="0" * 64, fields=fields
    )

    class Payload:
        Data = {f"C{i}": i + 1 for i in range(21)}

    with pytest.raises(ContactError, match="twenty"):
        asyncio.run(asset_contacts.bind_contacts(None, None, schema, Payload, {}, {}))
    guard = ContactGuard(
        policy_sha256="0" * 64, after={"C0": [ContactRef(contact_id=1, valid_id=1)]}
    )
    with pytest.raises(ContactError):
        asset_contacts.same_guard(guard, None)

    class Proposal:
        contact_guard = None

    assert asset_contacts.preview_changes(Proposal) == {}


def test_settings_require_contact_paths_in_asset_fields():
    from kix_mcp_server.asset_config import AssetWriteSettings

    base = dict(base_url="https://example.invalid/api/v1", username="w", password="p")
    with pytest.raises(ValueError, match="KIX_WRITE_ASSET_FIELDS"):
        AssetWriteSettings(
            **base, asset_fields={"4": ["General.Vendor"]}, asset_contact_fields=POLICY
        )
    ok = AssetWriteSettings(
        **base, asset_fields={"4": ["General.Owner"]}, asset_contact_fields=POLICY
    )
    assert ok.asset_contact_fields["4"]["General.Owner"].contact_ids == [5, 6]


def test_writable_contacts_only_for_simple_profiled_leaves():
    from kix_mcp_server.models.asset_schema import parse_schema, writable_contacts

    definition = [
        {
            "Key": "G",
            "Name": "G",
            "Input": {"Type": "Dummy"},
            "CountMax": 1,
            "Sub": [
                {"Key": "One", "Input": {"Type": "Contact"}, "CountMax": 1},
                {"Key": "Many", "Input": {"Type": "Contact"}, "CountMax": 2},
                {
                    "Key": "Parent",
                    "Input": {"Type": "Contact"},
                    "CountMax": 1,
                    "Sub": [{"Key": "Child", "Input": {"Type": "Text"}, "CountMax": 1}],
                },
                {"Key": "Text", "Input": {"Type": "Text"}, "CountMax": 1},
            ],
        },
        {
            "Key": "Multi",
            "Input": {"Type": "Dummy"},
            "CountMax": 2,
            "Sub": [{"Key": "Deep", "Input": {"Type": "Contact"}, "CountMax": 1}],
        },
    ]
    schema = parse_schema(
        {"ClassID": 4, "DefinitionID": 1, "Version": 1, "Definition": definition}, 4
    )
    assert writable_contacts(schema, {}) is schema
    paths = ["G.One", "G.Many", "G.Parent", "G.Text", "Multi.Deep"]
    view = writable_contacts(schema, {"4": {p: None for p in paths}})
    supported = {f.path for f in view.fields if f.supported}
    assert {"G.One", "G.Many", "G.Text"} <= supported
    assert not {"G.Parent", "Multi.Deep"} & supported
    assert not next(f for f in schema.fields if f.path == "G.One").supported


def test_contact_values_in_schema_helpers():
    from kix_mcp_server.models.asset_schema import AssetField, AssetSchema, equivalent_data

    field = AssetField(
        path="G.O",
        label="o",
        input_type="Contact",
        required=False,
        minimum=0,
        maximum=1,
        supported=True,
    )
    schema = AssetSchema(
        class_id=4, definition_id=1, definition_version=1, fingerprint="0" * 64, fields=[field]
    )
    assert equivalent_data({"G.O": 6}, {"G.O": "6"}, schema)
    assert not equivalent_data({"G.O": 6}, {"G.O": "7"}, schema)
    from kix_mcp_server.models.asset_schema import validate_value

    assert validate_value(field, "") == ""
    with pytest.raises(KixError):
        validate_value(field, "06")


async def test_same_contact_is_no_change_and_shared_lookup(contacts, monkeypatch):
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": {**owner(5), "General.Vendor": "Changed"}},
        )
        assert "contact_changes" not in r.structured_content
        backup = {**OWNER, "Key": "Backup", "Name": "Backup"}
        contacts["definition"][0]["Sub"].append(backup)
        contacts["data"]["General"]["Backup"] = 5
        paths = [*FIELDS, "General.Owner", "General.Backup"]
        policy = {
            "4": {"General.Owner": {"contact_ids": [5, 6]}, "General.Backup": {"contact_ids": [5]}}
        }
        monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": paths}))
        monkeypatch.setenv("KIX_WRITE_ASSET_CONTACT_FIELDS", json.dumps(policy))
        contacts["contact_calls"].clear()
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update", {"asset_id": 1, "attributes": {"General.Vendor": "X"}}
            )
        ).structured_content
        assert plan["operation"] == "update_asset" and contacts["contact_calls"] == [5]


@pytest.fixture
def multi(contacts, monkeypatch):
    team = {**OWNER, "Key": "Team", "Name": "Team", "CountMax": 3}
    contacts["definition"][0]["Sub"].append(team)
    contacts["data"]["General"]["Team"] = ["5"]
    paths = [*FIELDS, "General.Owner", "General.Team"]
    policy = {
        "4": {"General.Owner": {"contact_ids": [5, 6]}, "General.Team": {"contact_ids": [5, 6, 7]}}
    }
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": paths}))
    monkeypatch.setenv("KIX_WRITE_ASSET_CONTACT_FIELDS", json.dumps(policy))
    return contacts


def team(*ids):
    return {"General.Team": {"contact_ids": list(ids)}}


async def test_multi_contact_update_executes_and_verifies(multi):
    async with Client(create_server()) as c:
        plan = await prepare(c, asset_id=1, attributes=team(5, 6))
        assert plan["contact_changes"]["General.Team"]["before"] == [
            {"contact_id": 5, "valid_id": 1, "status": "available"}
        ]
        after = plan["contact_changes"]["General.Team"]["after"]
        assert [x["contact_id"] for x in after] == [5, 6]
        approve_asset_plan(**ids(plan))
        receipt = (await c.call_tool("kix_update_asset", ids(plan))).structured_content
    assert multi["post_payload"]["ConfigItemVersion"]["Data"]["General"]["Team"] == [5, 6]
    assert not receipt["replayed"]


@pytest.mark.parametrize("attributes", [team(5, 5), {"General.Team": {"contact_ids": []}}])
async def test_multi_contact_shape_rejected(multi, attributes):
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_validate_asset_update",
            {"asset_id": 1, "attributes": attributes},
            raise_on_error=False,
        )
    assert r.is_error and multi["post_count"] == 0


@pytest.mark.parametrize(
    "attributes, text",
    [
        ({"General.Team": {"contact_ids": [5, 6, 7, 1]}}, "invalid value count"),
        ({"General.Team": {"contact_id": 5}}, "contact_ids selection"),
        (team(5, 9), "not approved"),
    ],
)
async def test_multi_contact_rejections(multi, attributes, text):
    async with Client(create_server()) as c:
        report = (
            await c.call_tool(
                "kix_validate_asset_update", {"asset_id": 1, "attributes": attributes}
            )
        ).structured_content
    assert any(text in i["message"] for i in report["issues"]), report
    assert multi["post_count"] == 0


async def test_multi_value_unchanged_list_is_no_change(multi):
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": {**team(5), "General.Vendor": "Changed"}},
        )
    assert "contact_changes" not in r.structured_content


def test_multi_value_schema_helpers():
    from kix_mcp_server.models.asset_contact_writes import contact_ids
    from kix_mcp_server.models.asset_schema import (
        AssetField,
        AssetSchema,
        equivalent_data,
        validate_value,
    )

    field = AssetField(
        path="G.T",
        label="t",
        input_type="Contact",
        required=True,
        minimum=1,
        maximum=3,
        supported=True,
    )
    schema = AssetSchema(
        class_id=4, definition_id=1, definition_version=1, fingerprint="0" * 64, fields=[field]
    )
    assert equivalent_data({"G.T": [5, 6]}, {"G.T": ["5", "6"]}, schema)
    assert not equivalent_data({"G.T": [5, 6]}, {"G.T": ["6", "5"]}, schema)
    assert validate_value(field, [5]) == [5]
    for bad in ("5", [], [1, 2, 3, 4], [5, "5"]):
        with pytest.raises(KixError):
            validate_value(field, bad)
    assert contact_ids(None) == [] and contact_ids("7") == [7]


def _contact_schema(maximum, count=1):
    from kix_mcp_server.models.asset_schema import AssetField, AssetSchema

    group = AssetField(
        path="G",
        label="g",
        input_type="Dummy",
        required=False,
        minimum=0,
        maximum=1,
        supported=False,
    )
    fields = [
        AssetField(
            path=f"G.C{i}",
            label="c",
            input_type="Contact",
            required=False,
            minimum=0,
            maximum=maximum,
            supported=True,
        )
        for i in range(count)
    ]
    return AssetSchema(
        class_id=4,
        definition_id=1,
        definition_version=1,
        fingerprint="0" * 64,
        fields=[group, *fields],
    )


def test_reference_limit():
    import asyncio

    from kix_mcp_server.models.asset_contact_writes import ContactError
    from kix_mcp_server.writes import asset_contacts

    class Payload:
        Data = {"G": {"C0": list(range(1, 22)), "C1": list(range(30, 51))}}

    with pytest.raises(ContactError, match="forty"):
        asyncio.run(
            asset_contacts.bind_contacts(None, None, _contact_schema(25, 2), Payload, {}, {})
        )


async def test_invalid_previous_value_shows_as_changed():
    from types import SimpleNamespace

    from kix_mcp_server.models.asset_contact_writes import ContactFieldPolicy
    from kix_mcp_server.writes.asset_contacts import bind_contacts

    schema = _contact_schema(3)

    class Fake:
        async def get_contact_ref(self, contact_id):
            return ContactRef(contact_id=contact_id, valid_id=1)

        async def get_schema(self, class_id):
            return schema

    class Payload:
        Data = {"G": {"C0": [5]}}

    config = SimpleNamespace(
        asset_contact_fields={"4": {"G.C0": ContactFieldPolicy(contact_ids=[5])}}
    )
    guard = await bind_contacts(Fake(), config, schema, Payload, {"G.C0": "bad"}, {"G.C0": 1})
    assert guard.before["G.C0"][0].status == "invalid"
