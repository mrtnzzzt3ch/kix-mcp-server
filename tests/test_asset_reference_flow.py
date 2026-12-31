"""Asset references and valued groups through the existing asset preview/approval flow."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from fastmcp import Client
from pydantic import ValidationError
from test_asset_details import FIELDS
from test_asset_writes import asset_write, ids  # noqa: F401
from test_dialog_config import values
from test_workbench_storage import policy

from kix_mcp_server.api.asset_details import AssetDetailClient
from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.asset_config import AssetPolicy, AssetWriteSettings
from kix_mcp_server.dialog_config import parse_writer
from kix_mcp_server.models.asset_references import (
    AssetReferenceError,
    ReferenceFieldPolicy,
    reference_id,
    reference_ids,
)
from kix_mcp_server.models.asset_schema import (
    build_data,
    equivalent_data,
    flat_data,
    parse_schema,
    writable_groups,
    write_path,
)
from kix_mcp_server.models.workbench import WorkbenchProfile
from kix_mcp_server.server import create_server
from kix_mcp_server.writes import asset_references
from kix_mcp_server.writes.asset_store import approve_asset_plan


def reference(key, maximum=1, classes=("Room", "Building"), **extra):
    inp = {"Type": "CIClassReference", "ReferencedCIClassName": list(classes)} | extra
    return {"Key": key, "Name": key, "Input": inp, "CountMax": maximum}


PLACE = reference(
    "Place", ReferencedCIClassLinkType="Includes", ReferencedCIClassLinkDirection="Reverse"
)
GROUP = {
    "Key": "Port",
    "Name": "Port",
    "Input": {"Type": "Text"},
    "CountMin": 0,
    "CountMax": 5,
    "Sub": [
        {
            "Key": "Mode",
            "Input": {"Type": "Text", "Required": 1, "MaxLength": "50"},
            "CountMin": 1,
            "CountMax": 1,
        },
        {"Key": "Address", "Input": {"Type": "Text", "MaxLength": ""}, "CountMax": 20},
        reference("Net", classes=("Network",)),
    ],
}
ROW = "General.Port#1"
PATHS = [
    *FIELDS,
    "General.Place",
    "General.Tools",
    *(f"General.Port#{n}{c}" for n in (1, 2) for c in ("", ".Mode", ".Address", ".Net")),
]
POLICY = {
    "4": {
        "General.Place": {"class_ids": [8, 7]},
        "General.Tools": {"class_ids": [10]},
        f"{ROW}.Net": {"class_ids": [9]},
        "General.Port#2.Net": {"class_ids": [9]},
    }
}


@pytest.fixture
def world(asset_write, monkeypatch):  # noqa: F811
    sub = asset_write["definition"][0]["Sub"]
    sub.extend([PLACE, reference("Tools", 25, ("Software",)), GROUP])
    asset_write["data"]["General"]["Place"] = "50"
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": PATHS}))
    monkeypatch.setenv("KIX_WRITE_ASSET_REFERENCE_FIELDS", json.dumps(POLICY))
    targets = {
        50: (8, "Room"),
        51: (8, "Room"),
        52: (6, "Location"),
        53: (7, "Location"),
        60: (9, "Network"),
        70: (10, "Software"),
        71: (10, "Software"),
    }
    original = AssetDetailClient.get_asset

    async def get_asset(self, asset_id):
        if asset_id < 50:
            return await original(self, asset_id)
        target = targets.get(asset_id, 404)
        if isinstance(target, int):
            raise KixHTTPError("KIX request failed.", target)
        return SimpleNamespace(
            asset_id=asset_id,
            class_id=target[0],
            class_name=target[1],
            asset_number=f"N{asset_id}",
            name=f"Synthetic {asset_id}",
        )

    monkeypatch.setattr(AssetDetailClient, "get_asset", get_asset)
    asset_write["targets"] = targets
    return asset_write


def place(asset_id):
    return {"General.Place": {"asset_id": asset_id}}


async def update(c, attributes, **options):
    return await c.call_tool(
        "kix_prepare_asset_update", {"asset_id": 1, "attributes": attributes}, **options
    )


async def refused(c, attributes):
    r = await update(c, attributes, raise_on_error=False)
    assert r.is_error
    return r.content[0].text


async def report(c, attributes):
    r = await c.call_tool("kix_validate_asset_update", {"asset_id": 1, "attributes": attributes})
    return r.structured_content


async def test_reference_preview_names_targets_and_automatic_link(world):
    async with Client(create_server()) as c:
        plan = (await update(c, place(51))).structured_content
        shown = plan["reference_changes"]["General.Place"]
        assert shown["before"][0]["number"] == "N50"
        assert shown["after"] == [
            {
                "asset_id": 51,
                "class_name": "Room",
                "number": "N51",
                "name": "Synthetic 51",
                "status": "available",
            }
        ]
        assert shown["automatic_link"] == {"link_type": "Includes", "direction": "from_reference"}
        approve_asset_plan(**ids(plan))
        receipt = (await c.call_tool("kix_update_asset", ids(plan))).structured_content
    assert not receipt["replayed"] and world["post_count"] == 1
    assert world["post_payload"]["ConfigItemVersion"]["Data"]["General"]["Place"] == 51


async def test_create_with_references_and_group_rows(world):
    row = {
        ROW: "eth0",
        f"{ROW}.Mode": "static",
        f"{ROW}.Address": ["192.0.2.1", "192.0.2.2"],
        f"{ROW}.Net": {"asset_id": 60},
        "General.Port#2": "eth1",
        "General.Port#2.Mode": "dhcp",
        "General.Port#2.Net": {"asset_id": 60},  # shared target, read once
    }
    arguments = dict(
        class_id=4,
        name="Synthetic created",
        deployment_state_id=16,
        incident_state_id=1,
        attributes={
            "General.Vendor": "New",
            "Warranty.FirstUsage": "2026-11-28",
            "General.Tools": {"asset_ids": [70, 71]},
            **place(51),
            **row,
        },
    )
    async with Client(create_server()) as c:
        plan = (await c.call_tool("kix_prepare_asset", arguments)).structured_content
        assert plan["reference_changes"][f"{ROW}.Net"]["automatic_link"] == {
            "link_type": None,
            "direction": "to_reference",
        }
        approve_asset_plan(**ids(plan))
        receipt = (await c.call_tool("kix_create_asset", ids(plan))).structured_content
    assert receipt["asset_id"] == 2
    data = world["post_payload"]["ConfigItem"]["Version"]["Data"]["General"]
    assert data["Tools"] == [70, 71]
    assert data["Port"] == [
        {"Port": "eth0", "Mode": "static", "Address": ["192.0.2.1", "192.0.2.2"], "Net": 60},
        {"Port": "eth1", "Mode": "dhcp", "Net": 60},
    ]


async def test_existing_rows_are_preserved_and_extended(world):
    world["data"]["General"]["Port"] = [{"Port": "eth0", "Mode": "dhcp", "Net": "60"}]
    second = {"General.Port#2": "eth1", "General.Port#2.Mode": "dhcp"}
    async with Client(create_server()) as c:
        plan = (await update(c, second)).structured_content
        assert "reference_changes" not in plan and set(plan["changes"]) == set(second)
        approve_asset_plan(**ids(plan))
        await c.call_tool("kix_update_asset", ids(plan))
        data = world["post_payload"]["ConfigItemVersion"]["Data"]["General"]["Port"]
        assert data == [
            {"Port": "eth0", "Mode": "dhcp", "Net": "60"},
            {"Port": "eth1", "Mode": "dhcp"},
        ]
        world["data"]["General"]["Port"].append({"Port": "eth2", "Mode": "dhcp"})
        assert "more group rows" in await refused(c, {"General.Vendor": "Other"})
    assert world["post_count"] == 1


async def test_group_rows_need_required_entries_and_no_gaps(world):
    async with Client(create_server()) as c:
        found = await report(c, {ROW: "eth0"})
        assert found["issues"][0]["path"] == f"{ROW}.Mode"
        found = await report(c, {"General.Port#2": "eth1", "General.Port#2.Mode": "dhcp"})
        assert "without gaps" in found["issues"][0]["message"]
        assert "entry" in await refused(c, {ROW: "eth0"})


@pytest.mark.parametrize(
    "target, text",
    [
        (99, "not readable"),
        (52, "not approved"),
        (53, "does not match the class definition"),
        (1, "must not reference itself"),
    ],
)
async def test_unusable_targets_block_before_any_write(world, target, text):
    async with Client(create_server()) as c:
        assert text in await refused(c, place(target))
        found = await report(c, place(target))
    assert found["issues"][0]["code"] == "reference_blocked" and world["post_count"] == 0


async def test_typed_arguments_and_valid_draft(world):
    async with Client(create_server()) as c:
        found = await report(c, {"General.Place": "51"})
        assert found["issues"][0]["message"] == "A typed asset_id selection is required."
        found = await report(c, {"General.Tools": {"asset_id": 70}})
        assert found["issues"][0]["message"] == "A typed asset_ids selection is required."
        assert (await report(c, place(51)))["ready_for_prepare"] is True
        r = await update(c, {**place(50), "General.Vendor": "Changed"})
        assert "reference_changes" not in r.structured_content


async def test_unreadable_previous_and_authentication_errors(world):
    async with Client(create_server()) as c:
        world["targets"][50] = 404
        plan = (await update(c, place(51))).structured_content
        assert plan["reference_changes"]["General.Place"]["before"][0]["status"] == "unavailable"
        world["targets"][50] = 401
        await refused(c, place(51))
        world["targets"][51] = 401
        assert "not readable" not in await refused(c, place(51))


async def test_changed_target_or_policy_blocks_execution(world, monkeypatch):
    async with Client(create_server()) as c:
        plan = (await update(c, place(51))).structured_content
        approve_asset_plan(**ids(plan))
        world["targets"][51] = (7, "Building")
        r = await c.call_tool("kix_update_asset", ids(plan), raise_on_error=False)
        assert "changed since preview" in r.content[0].text
        world["targets"][51] = (8, "Room")
        changed = json.loads(json.dumps(POLICY))
        changed["4"]["General.Place"]["class_ids"] = [8]
        monkeypatch.setenv("KIX_WRITE_ASSET_REFERENCE_FIELDS", json.dumps(changed))
        r = await c.call_tool("kix_update_asset", ids(plan), raise_on_error=False)
        assert "policy changed" in r.content[0].text
    assert world["post_count"] == 0


async def test_schema_change_and_time_budget(world, monkeypatch):
    seen = []

    def change():
        seen.append(1)
        if len(seen) == limit:
            world["definition"][0]["Name"] = "Changed"

    async with Client(create_server()) as c:
        limit = 99
        world["on_schema"] = change
        await update(c, place(51))
        limit = len(seen)  # the last read belongs to the reference check
        seen.clear()
        assert "schema changed" in await refused(c, place(51))
        world["on_schema"] = None
        monkeypatch.setattr(asset_references, "REFERENCE_BUDGET", 0.01)

        async def slow(client, asset_id, cache):
            await asyncio.sleep(1)

        monkeypatch.setattr(asset_references, "_load", slow)
        assert "time budget" in await refused(c, place(51))


def schema_of(*nodes, policy=()):
    section = {"Key": "S", "Input": {"Type": "Dummy"}, "CountMax": 1, "Sub": list(nodes)}
    raw = {"ClassID": 4, "DefinitionID": 1, "Version": 1, "Definition": [section]}
    return writable_groups(parse_schema(raw, 4), policy)


async def test_bind_limits_and_invalid_previous_value():
    many = [reference(f"R{i}") for i in range(21)]
    schema = schema_of(*many)
    schema = schema.model_copy(
        update={"fields": [f.model_copy(update={"supported": True}) for f in schema.fields]}
    )

    def payload(data):
        return SimpleNamespace(Data={"S": data})

    async def bind(data, client=None, config=None, old=None, selected=()):
        return await asset_references.bind_references(
            client, config, schema, payload(data), old or {}, selected
        )

    with pytest.raises(AssetReferenceError, match="twenty"):
        await bind({f"R{i}": 1 for i in range(21)})
    wide = schema.model_copy(
        update={"fields": [f.model_copy(update={"maximum": 25}) for f in schema.fields[1:3]]}
    )
    wide.fields.insert(0, schema.fields[0])
    with pytest.raises(AssetReferenceError, match="forty"):
        await asset_references.bind_references(
            None,
            None,
            wide,
            payload({"R0": list(range(1, 22)), "R1": list(range(1, 22))}),
            {},
            (),
        )

    class Fake:
        async def get_asset(self, asset_id):
            return SimpleNamespace(
                asset_id=asset_id, class_id=8, class_name="Room", asset_number="1", name="x"
            )

        async def get_schema(self, class_id):
            return schema

    config = SimpleNamespace(
        asset_reference_fields={"4": {"S.R0": ReferenceFieldPolicy(class_ids=[8])}}
    )
    guard = await bind({"R0": 5}, Fake(), config, {"S.R0": "bad"}, ("S.R0",))
    assert guard.before["S.R0"][0].status == "invalid"


def test_reference_ids_are_canonical():
    assert reference_ids(None) == [] and reference_ids("7") == [7]
    for bad in ("07", True, 0, 10**10, "x"):
        with pytest.raises(AssetReferenceError):
            reference_id(bad)
    with pytest.raises(ValidationError):
        ReferenceFieldPolicy(class_ids=[1, 1])


def test_reference_descriptor_shapes():
    def one(**inp):
        node = {"Key": "R", "Input": {"Type": "CIClassReference"} | inp, "CountMax": 1}
        return schema_of(node).fields[1]

    assert one(ReferencedCIClassName="Room").reference_classes == ["Room"]
    assert one(ReferencedCIClassName="").reference_classes is None
    assert one().reference_link_type is None and one().reference_reverse is False
    for bad in (
        {"ReferencedCIClassName": {"x": 1}},
        {"ReferencedCIClassName": [1]},
        {"ReferencedCIClassLinkType": 5},
        {"ReferencedCIClassLinkDirection": 1},
    ):
        with pytest.raises(KixError, match="reference descriptor"):
            one(**bad)


@pytest.mark.parametrize(
    "length, expected", [("50", 50), ("", 2000), (None, 2000), (0, 2000), (9999, 2000)]
)
def test_text_length_accepts_perl_scalars(length, expected):
    node = {"Key": "T", "Input": {"Type": "Text", "MaxLength": length}}
    assert schema_of(node).fields[1].max_length == expected


@pytest.mark.parametrize("length", [-1, "-1", "5.0", " 5", True, [5], "٥"])
def test_text_length_rejects_everything_else(length):
    node = {"Key": "T", "Input": {"Type": "Text", "MaxLength": length}}
    with pytest.raises(KixError, match="text length"):
        schema_of(node)


def test_single_group_round_trip():
    product = {
        "Key": "Product",
        "Input": {"Type": "Text", "Required": 1},
        "CountMin": 1,
        "CountMax": 1,
        "Sub": [{"Key": "Version", "Input": {"Type": "Text"}, "CountMax": 1}],
    }
    paths = ("S.Product#1", "S.Product#1.Version")
    schema = schema_of(product, {"Key": "Free", "Input": {"Type": "Text"}}, policy=paths)
    wanted = {"S.Product#1.Version": "1.2", "S.Product#1": "Example", "S.Free": "x"}
    data = build_data(wanted, schema)
    assert data == {"S": {"Free": "x", "Product": {"Product": "Example", "Version": "1.2"}}}
    assert flat_data(data, schema) == wanted
    assert equivalent_data(wanted, flat_data(data, schema), schema)
    assert flat_data({"S": {"Product": "Example"}}, schema) == {"S.Product#1": "Example"}
    assert flat_data({"S": {"Product": None}}, schema) == {}
    with pytest.raises(KixError, match="Required"):
        build_data({}, schema)
    with pytest.raises(KixError, match="Required"):
        build_data({"S.Product#1.Version": "1.2"}, schema)
    # Without a row in the policy the group stays unsupported and blocks as before.
    with pytest.raises(KixError, match="unsupported field"):
        build_data({}, schema_of(product))
    with pytest.raises(KixError, match="complex"):
        flat_data(data, schema_of(product, {"Key": "Free", "Input": {"Type": "Text"}}))


def test_rows_can_only_be_cleared_from_the_end():
    group = {**GROUP, "Sub": GROUP["Sub"][1:2]}
    paths = ("S.Port#1", "S.Port#1.Address", "S.Port#2")
    schema = schema_of(group, policy=paths)
    first = {"S.Port#1": "a", "S.Port#2": ""}
    assert build_data(first, schema) == {"S": {"Port": [{"Port": "a"}]}}
    assert build_data({"S.Port#1": "", "S.Port#1.Address": []}, schema) == {}
    with pytest.raises(KixError, match="without gaps"):
        build_data({"S.Port#1": "", "S.Port#2": "b"}, schema)
    with pytest.raises(KixError, match="requires this entry"):
        build_data({"S.Port#1.Address": ["192.0.2.1"]}, schema)
    with pytest.raises(KixError, match="more group rows"):
        flat_data({"S": {"Port": [{"Port": "a", "Unknown": "x"}]}}, schema)


def test_unsuitable_groups_stay_unsupported():
    nested = {**GROUP, "Sub": [{**GROUP["Sub"][0], "Sub": [GROUP["Sub"][1]]}]}
    for node, row in ((nested, 1), (GROUP, 6), ({"Key": "Port", "Input": {"Type": "Text"}}, 1)):
        schema = schema_of(node, policy=(f"S.Port#{row}",))
        assert not any("#" in f.path for f in schema.fields)


@pytest.mark.parametrize("path", ["S.G#1", "S.G#9.C", "S.G", "G#1.C"])
def test_write_paths(path):
    assert write_path(path)


@pytest.mark.parametrize("path", ["S.G#0", "S.G#10", "S.G#1.C.D", "S#1.G#1", ".G#1", "S.G#", "#1"])
def test_invalid_write_paths(path):
    assert not write_path(path)


def test_settings_and_profiles_bind_reference_policies():
    base = dict(base_url="https://example.invalid/api/v1", username="w", password="p")
    with pytest.raises(ValueError, match="Reference write paths"):
        AssetWriteSettings(**base, asset_fields={"4": FIELDS}, asset_reference_fields=POLICY)
    with pytest.raises(ValidationError):
        AssetPolicy(fields={"4": [ROW]})  # numbered rows exist only in write policies
    data = policy()
    assert (
        "reference_fields"
        not in WorkbenchProfile.model_validate_json(json.dumps(data)).model_dump()["asset"]
    )
    data["asset"]["reference_fields"] = POLICY
    with pytest.raises(ValidationError, match="Reference write paths"):
        WorkbenchProfile.model_validate_json(json.dumps(data))
    data["asset"]["fields"] = {"4": PATHS}
    WorkbenchProfile.model_validate_json(json.dumps(data))
    with pytest.raises(ValidationError, match="no reference write policy"):
        WorkbenchProfile.model_validate_json(
            json.dumps(data | {"cmdb_profile_path": "/private/profile.json"})
        )


def test_dialog_builds_the_reference_policy():
    fields = dict(
        ADD_NOTE="false",
        UPDATE_ASSET="true",
        ASSET_FIELDS="4:" + ",".join(PATHS),
        ASSET_REFERENCE_FIELDS=json.dumps(POLICY),
        DEPLOYMENT_STATE_IDS="16",
        INCIDENT_STATE_IDS="1",
    )
    profile, errors, _ = parse_writer(values(**fields))
    assert not errors
    assert profile.asset.reference_fields["4"]["General.Place"].class_ids == [8, 7]
