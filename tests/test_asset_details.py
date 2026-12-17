"""Schema-bound selected attributes; no raw definitions/defaults or secret values in tools."""

import copy
import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server

DEFINITION = [
    {
        "Key": "General",
        "Name": "General",
        "Input": {"Type": "Dummy"},
        "CountMax": 1,
        "Sub": [
            {"Key": "Vendor", "Name": "Vendor", "Input": {"Type": "Text"}, "CountMax": 1},
            {"Key": "Model", "Name": "Model", "Input": {"Type": "Text"}, "CountMax": 1},
            {
                "Key": "Secret",
                "Name": "Private",
                "Input": {"Type": "Text", "Default": "hidden-default"},
                "CountMax": 1,
            },
            {
                "Key": "Attachment",
                "Name": "Attachment",
                "Input": {"Type": "Attachment"},
                "CountMax": 5,
            },
        ],
    },
    {
        "Key": "Network",
        "Name": "Network",
        "Input": {"Type": "Dummy"},
        "CountMax": 1,
        "Sub": [
            {"Key": "FQDN", "Name": "FQDN", "Input": {"Type": "Text"}, "CountMax": 8},
            {
                "Key": "NIC",
                "Name": "NIC",
                "Input": {"Type": "Text"},
                "CountMax": 10,
                "Sub": [{"Key": "IP", "Name": "IP", "Input": {"Type": "Text"}, "CountMax": 20}],
            },
        ],
    },
    {
        "Key": "Warranty",
        "Name": "Warranty",
        "Input": {"Type": "Dummy"},
        "CountMax": 1,
        "Sub": [
            {
                "Key": "FirstUsage",
                "Name": "First usage",
                "Input": {"Type": "Date", "Required": 1},
                "CountMin": 1,
                "CountMax": 1,
            }
        ],
    },
]
DATA = {
    "General": {
        "General": "",
        "Vendor": "Synthetic Inc",
        "Model": "Model 1",
        "Secret": "hidden-value",
    },
    "Network": {"FQDN": ["test.example.invalid"]},
    "Warranty": {"FirstUsage": "2026-11-28"},
}
FIELDS = ["General.Vendor", "General.Model", "Network.FQDN", "Warranty.FirstUsage"]
ASSET = dict(
    ConfigItemID=1,
    Number="0001",
    Name="Synthetic",
    ClassID=4,
    LastVersionID=7,
    CurDeplStateID=16,
    CurInciStateID=1,
    ChangeTime="2026-11-28 12:00:00",
)


@pytest.fixture
def details(monkeypatch):
    for k, v in {
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "reader",
        "PASSWORD": "synthetic",
    }.items():
        monkeypatch.setenv("KIX_" + k, v)
    monkeypatch.setenv("KIX_ASSET_FIELDS", json.dumps({"4": FIELDS}))
    state = dict(
        requests=[],
        definition=copy.deepcopy(DEFINITION),
        data=copy.deepcopy(DATA),
        definition_id=19,
        version_id=7,
        class_id=4,
        definitions=None,
        status=200,
    )

    def handler(r):
        state["requests"].append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        assert r.method == "GET"
        schema = dict(
            ClassID=state["class_id"],
            DefinitionID=state["definition_id"],
            Version=3,
            Definition=state["definition"],
        )
        if r.url.path.endswith("/definitions"):
            return httpx.Response(
                state["status"],
                json={
                    "ConfigItemClassDefinition": state["definitions"]
                    if state["definitions"] is not None
                    else [schema]
                },
            )
        if "/versions/" in r.url.path:
            return httpx.Response(
                state["status"],
                json={
                    "ConfigItemVersion": dict(
                        ConfigItemID=state.get("version_asset_id", 1),
                        ClassID=4,
                        VersionID=state["version_id"],
                        Name="Synthetic",
                        DeplStateID=16,
                        InciStateID=1,
                        Data=state["data"],
                        Definition=schema,
                    )
                },
            )
        return httpx.Response(state["status"], json={"ConfigItem": ASSET})

    from kix_mcp_server.api.asset_details import AssetDetailClient

    monkeypatch.setattr(
        "kix_mcp_server.tools.asset_details.AssetDetailClient",
        lambda settings: AssetDetailClient(settings, transport=httpx.MockTransport(handler)),
    )
    return state


async def test_schema_and_selected_attributes_through_mcp(details):
    async with Client(create_server()) as c:
        s = (await c.call_tool("kix_get_asset_schema", {"class_id": 4})).structured_content
        a = (await c.call_tool("kix_get_asset_attributes", {"asset_id": 1})).structured_content
    assert s["definition_id"] == 19 and s["definition_version"] == 3
    assert any(f["path"] == "Network.NIC.IP" and not f["supported"] for f in s["fields"])
    assert a["attributes"] == {
        p: v
        for p, v in zip(
            FIELDS,
            ["Synthetic Inc", "Model 1", ["test.example.invalid"], "2026-11-28"],
            strict=True,
        )
    }
    assert a["asset_id"] == 1 and a["version_id"] == 7 and a["definition_id"] == 19
    assert "hidden" not in json.dumps(s) and "hidden" not in json.dumps(a)
    assert not any(r.method in ("PATCH", "PUT") for r in details["requests"])


async def test_details_disabled_without_local_field_policy(details, monkeypatch):
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_get_asset_schema", {"class_id": 4}, raise_on_error=False)
    assert r.is_error and not details["requests"]


@pytest.mark.parametrize("change", [{"class_id": True}, {"class_id": 0}, {"class_id": 8}])
async def test_invalid_or_unapproved_schema_class_does_not_connect(details, change):
    async with Client(create_server()) as c:
        assert (await c.call_tool("kix_get_asset_schema", change, raise_on_error=False)).is_error
    assert not details["requests"]


@pytest.mark.parametrize("field", ["General.Attachment", "Network.NIC.IP", "General.Unknown"])
async def test_unsupported_and_unknown_configured_fields_are_not_returned(
    details, monkeypatch, field
):
    monkeypatch.setenv("KIX_ASSET_FIELDS", json.dumps({"4": [field]}))
    async with Client(create_server()) as c:
        assert (
            await c.call_tool("kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False)
        ).is_error


@pytest.mark.parametrize(
    "change",
    [
        {"version_id": 8},
        {"class_id": 9},
        {"data": []},
        {"data": {"General": {"Vendor": "x" * 2001}}},
    ],
)
async def test_invalid_attribute_response_fails_safely(details, change):
    details.update(change)
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False)
    assert r.is_error and "hidden-value" not in str(r.content)


async def test_definition_version_order_is_not_collection_order(details):
    schema = dict(ClassID=4, DefinitionID=19, Version=3, Definition=DEFINITION)
    details["definitions"] = [schema, schema | {"DefinitionID": 100, "Version": 1}]
    async with Client(create_server()) as c:
        r = (await c.call_tool("kix_get_asset_schema", {"class_id": 4})).structured_content
    assert r["definition_id"] == 19


async def test_detail_tools_discovered_without_configuration():
    async with Client(create_server()) as c:
        names = {t.name for t in await c.list_tools()}
    assert {"kix_get_asset_schema", "kix_get_asset_attributes"} <= names


def test_required_repeating_dummy_section_cannot_be_written_as_empty_data():
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.models.asset_schema import build_data, parse_schema

    schema = parse_schema(
        {
            "ClassID": 4,
            "DefinitionID": 19,
            "Version": 3,
            "Definition": [
                {
                    "Key": "Group",
                    "Name": "Group",
                    "Input": {"Type": "Dummy", "Required": 1},
                    "CountMin": 1,
                    "CountMax": 2,
                    "Sub": [
                        {
                            "Key": "Leaf",
                            "Name": "Leaf",
                            "Input": {"Type": "Text", "Required": 1},
                            "CountMin": 1,
                            "CountMax": 1,
                        }
                    ],
                }
            ],
        },
        4,
    )
    with pytest.raises(KixError, match="unsupported"):
        build_data({}, schema)


def test_backend_text_maximum_length_is_honored():
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.models.asset_schema import parse_schema, validate_value

    schema = parse_schema(
        {
            "ClassID": 4,
            "DefinitionID": 19,
            "Version": 3,
            "Definition": [
                {
                    "Key": "Code",
                    "Name": "Code",
                    "Input": {"Type": "Text", "MaxLength": 3},
                    "CountMax": 1,
                }
            ],
        },
        4,
    )
    with pytest.raises(KixError):
        validate_value(schema.fields[0], "four")


async def test_missing_attribute_policy_blocks_before_network(details, monkeypatch):
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False)
    assert r.is_error and not details["requests"]


@pytest.mark.parametrize(
    "definitions", [[], [dict(ClassID=4, DefinitionID=19, Version=3, Definition=DEFINITION)] * 2]
)
async def test_empty_or_ambiguous_schema_list_is_rejected(details, definitions):
    details["definitions"] = definitions
    async with Client(create_server()) as c:
        assert (
            await c.call_tool("kix_get_asset_schema", {"class_id": 4}, raise_on_error=False)
        ).is_error


@pytest.mark.parametrize(
    "method,args",
    [
        ("get_schema", (0,)),
        ("get_version", (1, True, 4)),
        ("create_asset", (False, None)),
        ("update_asset", (0, None)),
    ],
)
async def test_detail_write_api_guards_reject_invalid_identifiers(details, method, args):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.config import KixSettings
    from kix_mcp_server.tools.asset_details import AssetDetailClient

    async with AssetDetailClient(KixSettings()) as c:
        with pytest.raises(KixError):
            await getattr(c, method)(*args)
    assert [r.method for r in details["requests"]] == ["POST", "DELETE"]


async def test_version_include_requests_only_structured_definition_fields(details):
    async with Client(create_server()) as c:
        await c.call_tool("kix_get_asset_attributes", {"asset_id": 1})
    request = next(r for r in details["requests"] if "/versions/" in r.url.path)
    fields = request.url.params["fields"].split(",")
    assert "ConfigItemClassDefinition.Definition" in fields
    assert not any("DefinitionString" in field for field in fields)


async def test_backend_parent_asset_route_id_can_be_a_canonical_string(details):
    details["version_asset_id"] = "1"
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_get_asset_attributes", {"asset_id": 1})
    assert r.structured_content["asset_id"] == 1


@pytest.mark.parametrize("value", ["01", "0", "2", "not-an-id", True])
async def test_invalid_or_different_parent_route_id_is_rejected(details, value):
    details["version_asset_id"] = value
    async with Client(create_server()) as c:
        assert (
            await c.call_tool("kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False)
        ).is_error


async def test_schema_discovery_independent_of_value_policy(details, monkeypatch):
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    monkeypatch.setenv("KIX_ASSET_SCHEMA_CLASS_IDS", "[4]")
    async with Client(create_server()) as client:
        schema = (
            await client.call_tool("kix_get_asset_schema", dict(class_id=4))
        ).structured_content
        values = await client.call_tool(
            "kix_get_asset_attributes", dict(asset_id=1), raise_on_error=False
        )
    assert schema["class_id"] == 4 and values.is_error
    assert "hidden" not in json.dumps(schema)


@pytest.mark.parametrize(
    "raw", ["[true]", "[4,4]", "[0]", "[" + ",".join(str(i) for i in range(1, 102)) + "]"]
)
async def test_invalid_schema_policy_never_authenticates(details, monkeypatch, raw):
    monkeypatch.setenv("KIX_ASSET_SCHEMA_CLASS_IDS", raw)
    async with Client(create_server()) as client:
        result = await client.call_tool(
            "kix_get_asset_schema", dict(class_id=4), raise_on_error=False
        )
    assert result.is_error and not details["requests"]


# D2a: single Contact references are read only as bound IDs from a separate empty profile.
CONTACT_NODE = {"Key": "Owner", "Name": "Owner", "Input": {"Type": "Contact"}, "CountMax": 1}


def _contact_definition(details, *nodes, general=None):
    details["definition"][0]["Sub"].extend(copy.deepcopy(list(nodes)))
    if general is not None:
        details["definition"][0].update(general)


async def _attributes(raise_on_error=True):
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=raise_on_error
        )
    return result if not raise_on_error else result.structured_content


async def test_contact_references_are_absent_by_default(details):
    _contact_definition(details, CONTACT_NODE)
    details["data"]["General"]["Owner"] = "42"
    result = await _attributes()
    assert "contact_references" not in result and "42" not in json.dumps(result)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("42", {"status": "set", "contact_id": 42}),
        (7, {"status": "set", "contact_id": 7}),
        ("9999999999", {"status": "set", "contact_id": 9999999999}),
        ("", {"status": "empty", "contact_id": None}),
        (None, {"status": "empty", "contact_id": None}),
        ("007", {"status": "invalid", "contact_id": None}),
        ("0", {"status": "invalid", "contact_id": None}),
        (0, {"status": "invalid", "contact_id": None}),
        (-3, {"status": "invalid", "contact_id": None}),
        (True, {"status": "invalid", "contact_id": None}),
        (4.0, {"status": "invalid", "contact_id": None}),
        ("12345678901", {"status": "invalid", "contact_id": None}),
        (10**10, {"status": "invalid", "contact_id": None}),
        ("4 2", {"status": "invalid", "contact_id": None}),
        ("42\n", {"status": "invalid", "contact_id": None}),
        ("\uff14\uff12", {"status": "invalid", "contact_id": None}),
        ("person@example.invalid", {"status": "invalid", "contact_id": None}),
        (["42"], {"status": "invalid", "contact_id": None}),
        ({"Owner": "42"}, {"status": "invalid", "contact_id": None}),
    ],
)
async def test_contact_reference_value_contract(details, monkeypatch, value, expected):
    _contact_definition(details, CONTACT_NODE)
    details["data"]["General"]["Owner"] = value
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": ["General.Owner"]}))
    result = await _attributes()
    assert result["contact_references"] == {"General.Owner": expected}
    assert result["attributes"]["General.Vendor"] == "Synthetic Inc"
    if expected["status"] == "invalid":
        assert "example.invalid" not in json.dumps(result["contact_references"])


async def test_missing_contact_value_and_top_level_field_are_empty_or_set(details, monkeypatch):
    details["definition"].append(copy.deepcopy(CONTACT_NODE) | {"Key": "User"})
    _contact_definition(details, CONTACT_NODE)
    details["data"]["User"] = "5"
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": ["User", "General.Owner"]}))
    result = await _attributes()
    assert result["contact_references"] == {
        "User": {"status": "set", "contact_id": 5},
        "General.Owner": {"status": "empty", "contact_id": None},
    }


async def test_contact_profile_alone_enables_only_contact_ids(details, monkeypatch):
    _contact_definition(details, CONTACT_NODE)
    details["data"]["General"]["Owner"] = "42"
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": ["General.Owner"]}))
    result = await _attributes()
    assert result["attributes"] == {}
    assert result["contact_references"] == {"General.Owner": {"status": "set", "contact_id": 42}}
    assert "Synthetic Inc" not in json.dumps(result)
    gets = [r.url.path for r in details["requests"] if r.method == "GET"]
    assert len(gets) == 2 and not any("/contacts" in path for path in gets)


async def test_contact_profile_for_other_class_keeps_existing_behaviour(details, monkeypatch):
    _contact_definition(details, CONTACT_NODE)
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"8": ["General.Owner"]}))
    result = await _attributes()
    assert "contact_references" not in result and result["attributes"]


async def test_contact_profile_for_other_class_without_value_profile_fails(details, monkeypatch):
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"8": ["General.Owner"]}))
    assert (await _attributes(raise_on_error=False)).is_error


async def test_contact_reading_adds_no_requests(details, monkeypatch):
    _contact_definition(details, CONTACT_NODE)
    await _attributes()
    before = [(r.method, r.url.path) for r in details["requests"]]
    details["requests"].clear()
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": ["General.Owner"]}))
    await _attributes()
    assert [(r.method, r.url.path) for r in details["requests"]] == before


@pytest.mark.parametrize(
    "case",
    [
        "unknown",
        "text",
        "multi",
        "sub",
        "repeated_group",
        "text_parent",
        "catalog",
    ],
)
async def test_unsupported_contact_configuration_fails_without_values(details, monkeypatch, case):
    node = copy.deepcopy(CONTACT_NODE)
    path = "General.Owner"
    general = None
    if case == "unknown":
        path = "General.Missing"
    elif case == "text":
        node["Input"] = {"Type": "Text"}
    elif case == "multi":
        node["CountMax"] = 2
    elif case == "sub":
        node["Sub"] = [{"Key": "Note", "Name": "Note", "Input": {"Type": "Text"}, "CountMax": 1}]
    elif case == "repeated_group":
        general = {"CountMax": 2}
    elif case == "text_parent":
        general = {"Input": {"Type": "Text"}}
    else:
        node["Input"] = {"Type": "GeneralCatalog", "Class": "Synthetic::Owner"}
    _contact_definition(details, node, general=general)
    details["data"]["General"]["Owner"] = "42"
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": [path]}))
    result = await _attributes(raise_on_error=False)
    assert result.is_error and "42" not in str(result.content)


async def test_unexpected_contact_group_shape_fails(details, monkeypatch):
    _contact_definition(details, CONTACT_NODE)
    details["data"]["General"] = "flattened"
    monkeypatch.delenv("KIX_ASSET_FIELDS")
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": ["General.Owner"]}))
    assert (await _attributes(raise_on_error=False)).is_error


@pytest.mark.parametrize(
    "profile",
    [
        "[]",
        '{"0":["General.Owner"]}',
        '{"4":[]}',
        '{"4":["General.Owner","General.Owner"]}',
        '{"4":["1bad"]}',
        '{"4":"General.Owner"}',
        "not-json",
    ],
)
async def test_invalid_contact_profile_fails_before_connecting(details, monkeypatch, profile):
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", profile)
    assert (await _attributes(raise_on_error=False)).is_error
    assert not details["requests"]


async def test_contact_fields_stay_unsupported_for_value_profiles(details, monkeypatch):
    _contact_definition(details, CONTACT_NODE)
    monkeypatch.setenv("KIX_ASSET_FIELDS", json.dumps({"4": ["General.Owner"]}))
    monkeypatch.setenv("KIX_ASSET_CONTACT_FIELDS", json.dumps({"4": ["General.Owner"]}))
    assert (await _attributes(raise_on_error=False)).is_error
    async with Client(create_server()) as c:
        s = await c.call_tool("kix_get_asset_schema", {"class_id": 4}, raise_on_error=False)
    assert s.is_error


def test_contact_profile_key_is_explicit_reader_context_key():
    from kix_mcp_server.context_config import READER_KEYS

    assert "KIX_ASSET_CONTACT_FIELDS" in READER_KEYS
