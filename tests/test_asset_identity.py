"""Bounded, independent identifier searches and explicit readback evidence, never writes."""

import copy
import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server


@pytest.fixture
def identity(monkeypatch):
    from kix_mcp_server.api.asset_identity import AssetIdentityClient

    for k, v in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + k, v)
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["Serial","Host"]}')
    monkeypatch.setenv("KIX_ASSET_IDENTITY_FIELDS", '{"4":["Serial","Host"]}')
    state = dict(
        requests=[],
        hits={"Serial": [1], "Host": [1], "@number": [1]},
        values={1: {"Serial": "SN01", "Host": "host01"}},
        status={},
        changed=False,
        schema_changed=False,
    )
    state["definition"] = [
        dict(Key=k, Input={"Type": "Text"}, Searchable=1) for k in ("Serial", "Host")
    ]

    def metadata(aid):
        return dict(
            ConfigItemID=aid,
            ClassID=4,
            Number=state.get("number", f"{aid:04}"),
            Name=f"Synthetic {aid}",
            LastVersionID=7,
            ChangeTime="2026-12-03 12:00:00",
        )

    def handler(r):
        state["requests"].append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        assert r.method == "GET"
        path = r.url.path.removeprefix("/api/v1/")
        if path in state["status"]:
            return httpx.Response(state["status"][path], json={})
        schema = dict(ClassID=4, DefinitionID=19, Version=1, Definition=state["definition"])
        if path.endswith("/definitions"):
            times = sum(x.url.path.endswith("/definitions") for x in state["requests"])
            if times > 1 and state["schema_changed"]:
                schema["DefinitionID"] = 20
            return httpx.Response(200, json={"ConfigItemClassDefinition": [schema]})
        if path == "cmdb/configitems":
            search = json.loads(r.url.params["search"])["ConfigItem"]["AND"]
            assert search[0] == dict(Field="ClassID", Operator="EQ", Type="NUMERIC", Value=4)
            term = search[1]
            field = (
                term["Field"].removeprefix("CurrentVersion.Data.")
                if term["Field"] != "Number"
                else "@number"
            )
            assert term["Operator"] == "EQ"
            assert r.url.params["limit"] == "5" and r.url.params["offset"] == "0"
            return httpx.Response(
                200,
                json={
                    "ConfigItem": [
                        metadata(i) | state.get("search_overrides", {})
                        for i in state["hits"].get(field, [])
                    ]
                },
            )
        aid = int(path.split("/")[2])
        if "/versions/" in path:
            schema["DefinitionID"] = state.get("version_definition_id", 19)
            return httpx.Response(
                200,
                json={
                    "ConfigItemVersion": dict(
                        ConfigItemID=aid,
                        ClassID=4,
                        VersionID=7,
                        Data=state["values"].get(aid, {}),
                        Definition=schema,
                    )
                },
            )
        data = metadata(aid) | state.get("asset_overrides", {})
        count = sum(x.url.path == r.url.path for x in state["requests"])
        if count > 1 and state.get("second_metadata_status"):
            return httpx.Response(state["second_metadata_status"], json={})
        if state["changed"] and count > 1:
            data["ChangeTime"] = "2026-12-03 12:01:00"
        return httpx.Response(200, json={"ConfigItem": data})

    monkeypatch.setattr(
        "kix_mcp_server.tools.asset_identity.AssetIdentityClient",
        lambda settings: AssetIdentityClient(settings, transport=httpx.MockTransport(handler)),
    )
    return state


async def call(args, *, raise_on_error=True, tool="kix_identify_asset"):
    async with Client(create_server(modules=("assets",))) as client:
        assert tool in {t.name for t in await client.list_tools()}
        return await client.call_tool(tool, args, raise_on_error=raise_on_error)


@pytest.mark.parametrize("number", ["0001", "123456789", "CI-001"])
async def test_required_number_tool_preserves_string_and_reuses_identity_rules(identity, number):
    identity["number"] = number
    args = {"class_id": 4, "asset_number": number}
    expected = (await call(args)).structured_content
    identity["requests"].clear()
    result = (await call(args, tool="kix_identify_asset_by_number")).structured_content
    assert result == expected and result["status"] == "one_visible_candidate"
    searches = [r for r in identity["requests"] if r.url.path.endswith("/configitems")]
    term = json.loads(searches[0].url.params["search"])["ConfigItem"]["AND"][1]
    assert term["Value"] == number and type(term["Value"]) is str
    assert not any("/versions/" in r.url.path for r in identity["requests"])


async def test_required_number_tool_schema_and_module_boundary():
    async with Client(create_server(modules=("assets",))) as client:
        tools = {t.name: t for t in await client.list_tools()}
        schema = tools["kix_identify_asset_by_number"].inputSchema
        assert {"class_id", "asset_number"} <= set(schema["required"])
        assert schema["properties"]["asset_number"]["type"] == "string"
        assert "anyOf" not in schema["properties"]["asset_number"]
    async with Client(create_server(modules=())) as client:
        assert "kix_identify_asset_by_number" not in {t.name for t in await client.list_tools()}
        assert (
            await client.call_tool("kix_identify_asset_by_number", {}, raise_on_error=False)
        ).is_error


@pytest.mark.parametrize("number", [None, 1234, True, "", " 0001", "0001\n"])
async def test_required_number_tool_invalid_values_never_authenticate(identity, number):
    result = await call(
        {"class_id": 4, "asset_number": number},
        tool="kix_identify_asset_by_number",
        raise_on_error=False,
    )
    assert result.is_error and not identity["requests"]


async def test_required_number_tool_preserves_policy_gate(identity, monkeypatch):
    monkeypatch.setenv("KIX_ASSET_IDENTITY_FIELDS", "{}")
    result = await call(
        {"class_id": 4, "asset_number": "0001"},
        tool="kix_identify_asset_by_number",
        raise_on_error=False,
    )
    assert result.is_error and not identity["requests"]


async def test_required_number_tool_does_not_hide_api_errors(identity):
    identity["status"]["cmdb/configitems"] = 403
    result = await call(
        {"class_id": 4, "asset_number": "0001"},
        tool="kix_identify_asset_by_number",
        raise_on_error=False,
    )
    assert result.is_error


async def test_agreeing_identifiers_are_one_visible_candidate(identity):
    report = (
        await call(dict(class_id=4, identifiers={"Serial": "SN01", "Host": "host01"}))
    ).structured_content
    assert report["status"] == "one_visible_candidate"
    assert report["candidates"][0]["all_identifiers_match"]
    assert report["candidates"][0]["comparisons"]["Serial"]["value"] == "SN01"
    assert len(identity["requests"]) == 9  # auth +2schema +2search +3candidate +logout
    assert not any(
        "include" in r.url.params for r in identity["requests"] if "/versions/" not in r.url.path
    )


async def test_split_matches_are_not_hidden_by_and_search(identity):
    identity["hits"]["Host"] = [2]
    identity["values"][2] = {"Serial": "other", "Host": "host01"}
    identity["values"][1]["Host"] = "other"
    report = (
        await call(dict(class_id=4, identifiers={"Serial": "SN01", "Host": "host01"}))
    ).structured_content
    assert report["status"] == "split_matches" and len(report["candidates"]) == 2


async def test_duplicate_serial_is_ambiguous(identity):
    identity["hits"]["Serial"] = [1, 2]
    identity["values"][2] = copy.deepcopy(identity["values"][1])
    report = (await call(dict(class_id=4, identifiers={"Serial": "SN01"}))).structured_content
    assert report["status"] == "multiple_visible_candidates"


async def test_number_only_preserves_leading_zero_and_uses_no_data(identity):
    report = (await call(dict(class_id=4, asset_number="0001"))).structured_content
    assert report["status"] == "one_visible_candidate"
    assert not any("/versions/" in r.url.path for r in identity["requests"])


@pytest.mark.parametrize(
    "args",
    [
        {},
        dict(class_id=True, asset_number="0001"),
        dict(class_id=4, asset_number=1234),
        dict(class_id=4),
        dict(class_id=4, identifiers={"Serial": ""}),
        dict(class_id=4, identifiers={"Serial": " SN01"}),
        dict(class_id=4, identifiers={"Serial": "\x1b"}),
        dict(class_id=4, identifiers={"Raw.Data": "x"}),
        dict(
            class_id=4, identifiers={"Serial": "a", "Host": "b", "Extra": "c"}, asset_number="0001"
        ),
    ],
)
async def test_invalid_or_unapproved_inputs_never_authenticate(identity, args):
    result = await call(args, raise_on_error=False)
    assert result.is_error and not identity["requests"]


@pytest.mark.parametrize("setting", ["KIX_ASSET_IDENTITY_FIELDS", "KIX_ASSET_FIELDS"])
async def test_separate_policies_required_before_auth(identity, monkeypatch, setting):
    monkeypatch.setenv(setting, "{}")
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error and not identity["requests"]


@pytest.mark.parametrize("searchable", [None, False, 0])
async def test_searchability_is_not_inferred(identity, searchable):
    identity["definition"][0]["Searchable"] = searchable
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error and not any(
        r.url.path.endswith("/configitems") for r in identity["requests"]
    )


@pytest.mark.parametrize(
    "path,status,incomplete",
    [
        ("cmdb/configitems", 403, False),
        ("cmdb/configitems/1", 403, True),
        ("cmdb/configitems/1/versions/7", 404, True),
        ("cmdb/configitems/1", 401, False),
        ("cmdb/configitems/1", 500, False),
    ],
)
async def test_permissions_are_not_empty_success(identity, path, status, incomplete):
    identity["status"][path] = status
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    if incomplete:
        assert result.structured_content["status"] == "incomplete"
    else:
        assert result.is_error


@pytest.mark.parametrize("kind", ["changed", "schema_changed"])
async def test_drift_never_confirms_identity(identity, kind):
    identity[kind] = True
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error or result.structured_content["status"] == "incomplete"


async def test_full_page_is_incomplete(identity):
    identity["hits"]["Serial"] = [1, 2, 3, 4, 5]
    report = (await call(dict(class_id=4, identifiers={"Serial": "SN01"}))).structured_content
    assert report["status"] == "incomplete" and report["searches"][0]["page_limit_reached"]


async def test_missing_and_mismatched_values_not_normalized(identity):
    identity["values"][1] = {"Serial": "sn01", "Other": "private"}
    report = (
        await call(dict(class_id=4, identifiers={"Serial": "SN01", "Host": "host01"}))
    ).structured_content
    assert report["status"] == "no_visible_candidate"
    assert report["candidates"][0]["comparisons"]["Host"]["status"] == "missing"
    assert "private" not in json.dumps(report)


async def test_empty_search_is_not_a_global_absence_claim(identity):
    identity["hits"]["Serial"] = []
    report = (await call(dict(class_id=4, identifiers={"Serial": "SN01"}))).structured_content
    assert report["status"] == "no_visible_candidate" and not report["candidates"]


async def test_three_searches_union_is_bounded_to_ten_candidates(identity):
    identity["hits"] = {
        "Serial": list(range(1, 6)),
        "Host": list(range(6, 11)),
        "@number": list(range(11, 16)),
    }
    report = (
        await call(
            dict(class_id=4, identifiers={"Serial": "SN01", "Host": "host01"}, asset_number="0001")
        )
    ).structured_content
    assert report["status"] == "incomplete" and report["candidate_limit_reached"]
    assert len(report["candidates"]) == 10 and len(identity["requests"]) == 37


@pytest.mark.parametrize(
    "shape", [dict(Input={"Type": "Date"}), dict(CountMax=2), dict(Searchable="1")]
)
async def test_unsupported_identifier_schema_blocks_search(identity, shape):
    identity["definition"][0].update(shape)
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error
    assert not any(r.url.path.endswith("/configitems") for r in identity["requests"])


async def test_missing_version_is_incomplete(identity):
    identity["asset_overrides"] = {"LastVersionID": None}
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}))
    assert result.structured_content["status"] == "incomplete"
    assert not result.structured_content["candidates"][0]["comparisons"]


async def test_wrong_candidate_class_aborts(identity):
    identity["asset_overrides"] = {"ClassID": 5}
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error


async def test_cooperative_budget_fails_without_partial_success(identity, monkeypatch):
    import asyncio

    from kix_mcp_server.api.asset_identity import AssetIdentityClient

    async def stalled(self, request):
        await asyncio.sleep(0.02)

    monkeypatch.setattr(AssetIdentityClient, "_identify", stalled)
    monkeypatch.setattr("kix_mcp_server.api.asset_identity.IDENTITY_BUDGET", 0.001)
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error and "budget" in result.content[0].text
    assert len(identity["requests"]) == 2  # auth and own logout


async def test_policy_revocation_before_output_fails(identity, monkeypatch):
    from kix_mcp_server.api.asset_identity import AssetIdentityClient

    original = AssetIdentityClient.identify

    async def revoked(self, request):
        result = await original(self, request)
        monkeypatch.setenv("KIX_ASSET_IDENTITY_FIELDS", "{}")
        return result

    monkeypatch.setattr(AssetIdentityClient, "identify", revoked)
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error and not result.structured_content


async def test_wrong_search_class_aborts_before_target_read(identity):
    identity["search_overrides"] = {"ClassID": 5}
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error
    assert not any("/configitems/1" in r.url.path for r in identity["requests"])


async def test_version_definition_drift_is_incomplete_without_values(identity):
    identity["version_definition_id"] = 20
    report = (await call(dict(class_id=4, identifiers={"Serial": "SN01"}))).structured_content
    assert report["status"] == "incomplete"
    assert report["candidates"][0]["status"] == "drift"
    assert not report["candidates"][0]["comparisons"]


async def test_reader_subset_policy_is_checked_before_auth(identity, monkeypatch):
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["Host"]}')
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error and not identity["requests"]


def test_invalid_path_and_unknown_searchability_are_explicit():
    from pydantic import ValidationError

    from kix_mcp_server.models.asset_identity import AssetIdentityRequest
    from kix_mcp_server.models.asset_schema import fingerprint, parse_schema

    with pytest.raises(ValidationError):
        AssetIdentityRequest(class_id=4, identifiers={"Serial[1]": "x"})
    definition = [dict(Key="Serial", Input={"Type": "Text"})]
    schema = parse_schema(dict(ClassID=4, DefinitionID=19, Version=1, Definition=definition), 4)
    assert schema.fields[0].searchable is None
    assert schema.fingerprint == fingerprint(definition)


async def test_nested_single_text_identifier(identity, monkeypatch):
    identity["definition"] = [
        dict(
            Key="General",
            Input={"Type": "Dummy"},
            Sub=[dict(Key="Serial", Input={"Type": "Text"}, Searchable=1)],
        )
    ]
    identity["hits"] = {"General.Serial": [1]}
    identity["values"][1] = {"General": {"Serial": "SN01", "Private": "hidden-value"}}
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["General.Serial"]}')
    monkeypatch.setenv("KIX_ASSET_IDENTITY_FIELDS", '{"4":["General.Serial"]}')
    report = (
        await call(dict(class_id=4, identifiers={"General.Serial": "SN01"}))
    ).structured_content
    assert report["status"] == "one_visible_candidate"
    assert "hidden-value" not in json.dumps(report)


async def test_schema_text_length_is_honored_before_search(identity):
    identity["definition"][0]["Input"]["MaxLength"] = 2
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error
    assert not any(r.url.path.endswith("/configitems") for r in identity["requests"])


async def test_file_context_uses_only_bound_identity_and_value_profiles(tmp_path, monkeypatch):
    from kix_mcp_server.asset_config import AssetIdentityPolicy, AssetPolicy
    from kix_mcp_server.context import get_context

    folder = tmp_path / "reader-context"
    folder.mkdir(mode=0o700)
    path = folder / "reader.env"
    path.write_text(
        'KIX_ASSET_IDENTITY_FIELDS={"4":["Serial"]}\nKIX_ASSET_FIELDS={"4":["Serial"]}\n'
    )
    path.chmod(0o600)
    monkeypatch.setenv("KIX_MCP_CONTEXT_DIR", str(folder))
    monkeypatch.setenv("KIX_ASSET_IDENTITY_FIELDS", '{"5":["Wrong"]}')
    get_context.cache_clear()
    assert AssetIdentityPolicy().paths(4) == ("Serial",)
    assert AssetPolicy().paths(4) == ("Serial",)
    assert "5" not in AssetIdentityPolicy().identity_fields


@pytest.mark.parametrize("status", [403, 404, 401, 500])
async def test_second_metadata_error_never_returns_verified_values(identity, status):
    identity["second_metadata_status"] = status
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    if status in (403, 404):
        assert result.structured_content["status"] == "incomplete"
        assert not result.structured_content["candidates"][0]["comparisons"]
    else:
        assert result.is_error


async def test_repeated_dummy_parent_blocks_identity_search(identity, monkeypatch):
    identity["definition"] = [
        dict(
            Key="General",
            Input={"Type": "Dummy"},
            CountMax=2,
            Sub=[dict(Key="Serial", Input={"Type": "Text"}, Searchable=1)],
        )
    ]
    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["General.Serial"]}')
    monkeypatch.setenv("KIX_ASSET_IDENTITY_FIELDS", '{"4":["General.Serial"]}')
    result = await call(
        dict(class_id=4, identifiers={"General.Serial": "SN01"}), raise_on_error=False
    )
    assert result.is_error
    assert not any(r.url.path.endswith("/configitems") for r in identity["requests"])


async def test_reader_policy_revocation_before_output_fails(identity, monkeypatch):
    from kix_mcp_server.api.asset_identity import AssetIdentityClient

    original = AssetIdentityClient.identify

    async def revoked(self, request):
        result = await original(self, request)
        monkeypatch.setenv("KIX_ASSET_FIELDS", "{}")
        return result

    monkeypatch.setattr(AssetIdentityClient, "identify", revoked)
    result = await call(dict(class_id=4, identifiers={"Serial": "SN01"}), raise_on_error=False)
    assert result.is_error and not result.structured_content
