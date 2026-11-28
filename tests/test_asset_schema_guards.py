"""Definition/value bounds and policy gates before any business write."""

import pytest
from pydantic import ValidationError
from test_asset_details import DEFINITION

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.asset_config import AssetPolicy, AssetWriteSettings, validate_profiles
from kix_mcp_server.models.asset_schema import (
    build_data,
    flat_data,
    parse_schema,
    selected_attributes,
    validate_value,
)

RAW = dict(
    ClassID=4,
    DefinitionID=19,
    Version=3,
    Definition=[dict(Key="Code", Name="Code", Input={"Type": "Text"}, CountMax=1)],
)


@pytest.mark.parametrize(
    "change",
    [
        None,
        {"ClassID": True},
        {"ClassID": 5},
        {"Version": 0},
        {"Definition": None},
        {"Definition": [None]},
        {"Definition": [RAW["Definition"][0]] * 2},
        {"Definition": [dict(Key=f"F{i}", Name="F", Input={"Type": "Text"}) for i in range(101)]},
    ],
)
def test_malformed_schema_is_rejected(change):
    raw = None if change is None else RAW | change
    with pytest.raises(KixError):
        parse_schema(raw, 4)


@pytest.mark.parametrize(
    "change",
    [
        {"Key": "bad.key"},
        {"Key": None},
        {"Input": None},
        {"Name": "x" * 257},
        {"Input": {"Type": None}},
        {"CountMin": -1},
        {"CountMax": 0},
        {"CountMax": True},
        {"Input": {"Type": "Text", "Required": "yes"}},
        {"Input": {"Type": "Text", "MaxLength": -1}},
    ],
)
def test_invalid_field_descriptors_are_rejected(change):
    with pytest.raises(KixError):
        parse_schema(RAW | {"Definition": [RAW["Definition"][0] | change]}, 4)


def test_definition_depth_is_bounded():
    node = {"Key": "Leaf", "Name": "Leaf", "Input": {"Type": "Text"}}
    for i in range(5):
        node = {"Key": f"Group{i}", "Name": "Group", "Input": {"Type": "Dummy"}, "Sub": [node]}
    with pytest.raises(KixError):
        parse_schema(RAW | {"Definition": [node]}, 4)


@pytest.mark.parametrize(
    "profile",
    [
        {"04": ("Code",)},
        {"4": ()},
        {"4": ("Code", "Code")},
        {"4": ("../escape",)},
        {"x": ("Code",)},
        {str(i): ("Code",) for i in range(1, 12)},
    ],
)
def test_bad_local_policies_are_rejected(profile):
    with pytest.raises(ValueError):
        validate_profiles(profile)


def test_asset_status_allowlist_size_is_bounded():
    with pytest.raises(ValidationError):
        AssetWriteSettings(
            base_url="https://example.invalid/api/v1",
            username="writer",
            password="synthetic",
            asset_deployment_state_ids=tuple(range(1, 102)),
        )


def test_missing_write_class_is_not_approved():
    settings = AssetWriteSettings(
        base_url="https://example.invalid/api/v1", username="writer", password="synthetic"
    )
    with pytest.raises(KixError):
        settings.paths(4)
    with pytest.raises(KixError):
        AssetPolicy(fields={}).paths(4)


@pytest.mark.parametrize(
    "kind,value",
    [
        ("Text", None),
        ("Text", "x" * 2001),
        ("Text", "bad\ntext"),
        ("Date", "2026-02-30"),
        ("Date", "2026-1-01"),
        ("DateTime", "2026-11-28T12:00:00Z"),
    ],
)
def test_invalid_simple_values_are_rejected(kind, value):
    schema = parse_schema(
        RAW | {"Definition": [RAW["Definition"][0] | {"Input": {"Type": kind}}]}, 4
    )
    with pytest.raises(KixError):
        validate_value(schema.fields[0], value)


def test_required_array_counts_and_empty_values_are_checked():
    schema = parse_schema(
        RAW
        | {
            "Definition": [
                RAW["Definition"][0]
                | {"Input": {"Type": "Text", "Required": 1}, "CountMin": 1, "CountMax": 2}
            ]
        },
        4,
    )
    for value in ([], [""], ["1", "2", "3"]):
        with pytest.raises(KixError):
            validate_value(schema.fields[0], value)
    assert validate_value(schema.fields[0], ["1", "2"]) == ["1", "2"]


def test_date_time_and_multiline_text_are_supported_without_timezone_inference():
    for kind, value in [
        ("DateTime", "2026-11-28 12:34:56"),
        ("TextArea", "Line one\nLine two\ttext"),
    ]:
        schema = parse_schema(
            RAW | {"Definition": [RAW["Definition"][0] | {"Input": {"Type": kind}}]}, 4
        )
        assert validate_value(schema.fields[0], value) == value


def test_existing_unknown_keys_and_wrong_containers_cannot_be_preserved():
    schema = parse_schema(dict(ClassID=4, DefinitionID=19, Version=3, Definition=DEFINITION), 4)
    for data in ([], {"Unknown": "value"}, {"General": ["not a dict"]}):
        with pytest.raises(KixError):
            flat_data(data, schema)
    with pytest.raises(KixError):
        selected_attributes({"General": []}, schema, ("General.Vendor",))
    assert selected_attributes({}, schema, ("General.Vendor",)) == {"General.Vendor": None}
    assert flat_data({"General": {"Attachment": []}}, schema) == {}
    assert flat_data({"General": None}, schema) == {}
    assert flat_data({"General": {"Model": None}}, schema) == {}


def test_build_data_rejects_unknown_or_complex_fields():
    schema = parse_schema(dict(ClassID=4, DefinitionID=19, Version=3, Definition=DEFINITION), 4)
    for path in ("General.Unknown", "General.Attachment"):
        with pytest.raises(KixError):
            build_data({"Warranty.FirstUsage": "2026-11-28", path: "value"}, schema)
