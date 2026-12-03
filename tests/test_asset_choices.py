"""Bound catalogs and typed selection values, no name inference or hidden preservation writes."""

import copy
import json

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server


@pytest.fixture
def choices(monkeypatch):
    from kix_mcp_server.api.asset_details import AssetDetailClient
    from kix_mcp_server.writes import asset_store

    monkeypatch.setenv("KIX_ASSET_FIELDS", '{"4":["Vendor","Label"]}')
    monkeypatch.setenv("KIX_ASSET_CHOICE_FIELDS", '{"4":{"Vendor":"Synthetic::Vendor"}}')
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
        monkeypatch.setenv("KIX_WRITE_" + key, "writer" if key == "USERNAME" else value)
    for key, value in dict(
        ENABLED="true",
        ASSET_CREATE_ENABLED="true",
        ASSET_UPDATE_ENABLED="true",
        ASSET_FIELDS='{"4":["Vendor","Label"]}',
        ASSET_DEPLOYMENT_STATE_IDS="[16]",
        ASSET_INCIDENT_STATE_IDS="[1]",
        ASSET_CHOICE_FIELDS='{"4":{"Vendor":{"catalog_class":"Synthetic::Vendor","item_ids":[11,22]}}}',
    ).items():
        monkeypatch.setenv("KIX_WRITE_" + key, value)
    state = dict(
        requests=[],
        posts=0,
        data={"Vendor": "11", "Label": "Original"},
        name="Synthetic",
        version=7,
        status={},
        items={
            11: dict(ItemID=11, Class="Synthetic::Vendor", Name="Vendor A", ValidID=1),
            22: dict(ItemID=22, Class="Synthetic::Vendor", Name="Vendor B", ValidID=1),
        },
        definition=[
            dict(Key="Vendor", Input={"Type": "GeneralCatalog", "Class": "Synthetic::Vendor"}),
            dict(Key="Label", Input={"Type": "Text"}),
        ],
        response_items=None,
    )

    def handler(r):
        state["requests"].append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        path = r.url.path.removeprefix("/api/v1/")
        if path in state["status"]:
            return httpx.Response(state["status"][path], json={})
        schema = dict(
            ClassID=4,
            DefinitionID=state.get("definition_id", 19),
            Version=1,
            Definition=state["definition"],
        )
        if path == "system/generalcatalog":
            if state.get("on_list"):
                state["on_list"]()
            return httpx.Response(
                200,
                json={
                    "GeneralCatalogItem": state["response_items"]
                    if state["response_items"] is not None
                    else list(state["items"].values())
                },
            )
        if path.startswith("system/generalcatalog/"):
            iid = int(path.split("/")[-1])
            if state.get("on_item"):
                state["on_item"]()
            return httpx.Response(200, json={"GeneralCatalogItem": state["items"][iid]})
        if r.method == "POST":
            state["posts"] += 1
            body = json.loads(r.content)
            if path == "cmdb/configitems":
                version = body["ConfigItem"]["Version"]
                result = {"ConfigItemID": 1}
                code = 201
            else:
                version = body["ConfigItemVersion"]
                result = {"VersionID": 8}
                code = 200
            state["data"] = copy.deepcopy(version["Data"])
            if "Vendor" in state["data"]:
                state["data"]["Vendor"] = str(state["data"]["Vendor"])
            state["name"] = version["Name"]
            state["version"] = 8
            if state.get("after_post"):
                state["after_post"]()
            return httpx.Response(code, json=result)
        if path.endswith("/definitions"):
            return httpx.Response(200, json={"ConfigItemClassDefinition": [schema]})
        if "/versions/" in path:
            return httpx.Response(
                200,
                json={
                    "ConfigItemVersion": dict(
                        ConfigItemID=1,
                        ClassID=4,
                        VersionID=state["version"],
                        Data=state["data"],
                        Definition=schema,
                    )
                },
            )
        return httpx.Response(
            200,
            json={
                "ConfigItem": dict(
                    ConfigItemID=1,
                    Number="0001",
                    ClassID=4,
                    Name=state["name"],
                    LastVersionID=state["version"],
                    CurDeplStateID=16,
                    CurInciStateID=1,
                    ChangeTime=state.get("changed_time", "2026-12-03 12:00:00"),
                )
            },
        )

    def factory(config):
        return AssetDetailClient(config, transport=httpx.MockTransport(handler))

    for target in [
        "kix_mcp_server.tools.asset_details.AssetDetailClient",
        "kix_mcp_server.tools.asset_choices.AssetDetailClient",
        "kix_mcp_server.writes.asset_ops.AssetDetailClient",
    ]:
        monkeypatch.setattr(target, factory)
    state["store"] = asset_store
    return state


async def test_schema_and_value_lookup_through_mcp(choices):
    async with Client(create_server()) as c:
        schema = (await c.call_tool("kix_get_asset_schema", {"class_id": 4})).structured_content
        result = (await c.call_tool("kix_get_asset_attributes", {"asset_id": 1})).structured_content
    assert schema["fields"][0]["catalog_class"] == "Synthetic::Vendor"
    assert schema["fields"][0]["supported"]
    assert result["attributes"]["Vendor"] == "11"
    assert result["choices"]["Vendor"]["name"] == "Vendor A"


async def test_choice_list_is_schema_bound_and_minimal(choices):
    async with Client(create_server()) as c:
        assert "kix_list_asset_field_choices" in {t.name for t in await c.list_tools()}
        result = (
            await c.call_tool("kix_list_asset_field_choices", dict(class_id=4, field_path="Vendor"))
        ).structured_content
    assert result["count"] == 2
    request = next(r for r in choices["requests"] if r.url.path.endswith("/generalcatalog"))
    assert "include" not in request.url.params
    assert all(f.startswith("GeneralCatalogItem.") for f in request.url.params["fields"].split(","))


async def test_choice_list_gate_before_auth(choices, monkeypatch):
    monkeypatch.setenv("KIX_ASSET_CHOICE_FIELDS", "{}")
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_list_asset_field_choices",
            dict(class_id=4, field_path="Vendor"),
            raise_on_error=False,
        )
    assert result.is_error and not choices["requests"]


@pytest.mark.parametrize("operation", ["create", "update"])
async def test_typed_selection_preview_approval_execute_and_replay(choices, operation):
    args = dict(attributes={"Vendor": {"catalog_item_id": 22}})
    if operation == "create":
        args.update(class_id=4, name="Created", deployment_state_id=16, incident_state_id=1)
    else:
        args.update(asset_id=1)
    async with Client(create_server()) as c:
        result = (
            await c.call_tool(
                "kix_prepare_asset" if operation == "create" else "kix_prepare_asset_update", args
            )
        ).structured_content
        assert result["choice_changes"]["Vendor"]["after"]["name"] == "Vendor B"
        choices["store"].approve_asset_plan(result["plan_id"], result["sha256"])
        run = {k: result[k] for k in ("plan_id", "sha256")}
        receipt = (
            await c.call_tool(
                "kix_create_asset" if operation == "create" else "kix_update_asset", run
            )
        ).structured_content
        again = (
            await c.call_tool(
                "kix_create_asset" if operation == "create" else "kix_update_asset", run
            )
        ).structured_content
    assert not receipt["replayed"] and again["replayed"] and choices["posts"] == 1


@pytest.mark.parametrize(
    "value",
    [
        "22",
        "Vendor B",
        22,
        {"catalog_item_id": 0},
        {"catalog_item_id": True},
        {"catalog_item_id": 99},
    ],
)
async def test_untyped_or_unapproved_selection_never_posts(choices, value):
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_prepare_asset_update",
            dict(asset_id=1, attributes={"Vendor": value}),
            raise_on_error=False,
        )
    assert result.is_error and not choices["posts"]


async def test_unchanged_choice_id_is_noop_across_string_integer(choices):
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_prepare_asset_update",
            dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 11}}),
            raise_on_error=False,
        )
    assert result.is_error and not choices["posts"]


async def test_retained_choice_is_private_and_invalid_retained_value_blocks(choices):
    choices["items"][11]["ValidID"] = 2
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_prepare_asset_update",
            dict(asset_id=1, attributes={"Label": "Changed"}),
            raise_on_error=False,
        )
    assert result.is_error and not choices["posts"]
    assert "Vendor A" not in str(result.content)


async def test_explicit_replacement_of_invalid_old_choice_is_possible(choices):
    choices["items"][11]["ValidID"] = 2
    async with Client(create_server()) as c:
        result = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
    assert result["choice_changes"]["Vendor"]["before"]["status"] == "invalid"


async def test_catalog_label_drift_before_post_blocks_approved_plan(choices):
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
        choices["store"].approve_asset_plan(plan["plan_id"], plan["sha256"])
        choices["items"][22]["Name"] = "Renamed"
        result = await c.call_tool(
            "kix_update_asset", {k: plan[k] for k in ("plan_id", "sha256")}, raise_on_error=False
        )
    assert result.is_error and not choices["posts"]


async def test_catalog_drift_after_post_leaves_pending(choices):
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
        choices["store"].approve_asset_plan(plan["plan_id"], plan["sha256"])
        choices["after_post"] = lambda: choices["items"][22].update(Name="Renamed")
        args = {k: plan[k] for k in ("plan_id", "sha256")}
        result = await c.call_tool("kix_update_asset", args, raise_on_error=False)
        retry = await c.call_tool("kix_update_asset", args, raise_on_error=False)
    assert result.is_error and retry.is_error and choices["posts"] == 1


async def test_cached_before_label_never_crosses_catalog_binding(choices, monkeypatch):
    choices["definition"].append(
        dict(Key="Other", Input={"Type": "GeneralCatalog", "Class": "Synthetic::Other"})
    )
    choices["data"]["Other"] = "22"
    choices["items"][11].update(Class="Synthetic::Other", Name="Other label")
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", '{"4":["Vendor","Other"]}')
    monkeypatch.setenv(
        "KIX_WRITE_ASSET_CHOICE_FIELDS",
        '{"4":{"Vendor":{"catalog_class":"Synthetic::Vendor","item_ids":[22]},"Other":{"catalog_class":"Synthetic::Other","item_ids":[11]}}}',
    )
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(
                    asset_id=1,
                    attributes={
                        "Vendor": {"catalog_item_id": 22},
                        "Other": {"catalog_item_id": 11},
                    },
                ),
            )
        ).structured_content
    assert plan["choice_changes"]["Other"]["before"]["status"] == "invalid"
    assert plan["choice_changes"]["Other"]["before"]["name"] is None


@pytest.mark.parametrize("status", [403, 404, 401, 500])
async def test_selected_value_lookup_distinguishes_unavailable_from_errors(choices, status):
    choices["status"]["system/generalcatalog/11"] = status
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False
        )
    if status in (403, 404):
        assert result.structured_content["choices"]["Vendor"]["status"] == "unavailable"
    else:
        assert result.is_error


@pytest.mark.parametrize("raw", [True, 0, "00", "-1", "text", None, 1.0])
def test_catalog_ids_reject_ambiguous_values(raw):
    from kix_mcp_server.models.asset_choices import ChoiceError, choice_id

    with pytest.raises(ChoiceError):
        choice_id(raw)


@pytest.mark.parametrize("name", ["", "0", " x", "x\n", "x" * 257, 12])
def test_catalog_class_names_are_bounded_literals(name):
    from kix_mcp_server.models.asset_choices import catalog_name

    with pytest.raises(ValueError):
        catalog_name(name)


def test_duplicate_writer_ids_and_invalid_schema_catalog_are_rejected():
    from pydantic import ValidationError

    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.models.asset_choices import ChoiceFieldPolicy
    from kix_mcp_server.models.asset_schema import parse_schema

    with pytest.raises(ValidationError):
        ChoiceFieldPolicy(catalog_class="Synthetic", item_ids=[1, 1])
    with pytest.raises(KixError):
        parse_schema(
            dict(
                ClassID=4,
                DefinitionID=1,
                Version=1,
                Definition=[dict(Key="X", Input={"Type": "GeneralCatalog", "Class": 12})],
            ),
            4,
        )


@pytest.mark.parametrize("value", [None, ""])
async def test_missing_optional_choice_is_not_a_placeholder(choices, value):
    choices["data"]["Vendor"] = value
    async with Client(create_server()) as c:
        result = (await c.call_tool("kix_get_asset_attributes", {"asset_id": 1})).structured_content
    assert result["choices"]["Vendor"]["status"] == "missing"
    assert result["choices"]["Vendor"]["item_id"] is None


@pytest.mark.parametrize("kind", ["wrong_id", "malformed"])
async def test_corrupt_catalog_response_aborts(choices, kind):
    if kind == "wrong_id":
        choices["items"][11]["ItemID"] = 99
    else:
        choices["items"][11].pop("Name")
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False
        )
    assert result.is_error


@pytest.mark.parametrize(
    "items",
    [
        [dict(ItemID=11, Class="Other", Name="x", ValidID=1)],
        [dict(ItemID=11, Class="Synthetic::Vendor", Name="x", ValidID=2)],
        [dict(ItemID=11, Class="Synthetic::Vendor", Name="x", ValidID=1)] * 2,
        {},
        [
            dict(ItemID=22, Class="Synthetic::Vendor", Name="x", ValidID=1),
            dict(ItemID=11, Class="Synthetic::Vendor", Name="y", ValidID=1),
        ],
    ],
)
async def test_bad_catalog_pages_fail_closed(choices, items):
    choices["response_items"] = items
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_list_asset_field_choices",
            dict(class_id=4, field_path="Vendor"),
            raise_on_error=False,
        )
    assert result.is_error


async def test_empty_choice_page_is_valid_and_oversized_page_rejected(choices):
    choices["response_items"] = []
    async with Client(create_server()) as c:
        result = (
            await c.call_tool("kix_list_asset_field_choices", dict(class_id=4, field_path="Vendor"))
        ).structured_content
        assert result["count"] == 0
        choices["response_items"] = list(choices["items"].values())
        bad = await c.call_tool(
            "kix_list_asset_field_choices",
            dict(class_id=4, field_path="Vendor", limit=1),
            raise_on_error=False,
        )
    assert bad.is_error


@pytest.mark.parametrize("kind", ["schema", "policy"])
async def test_choice_discovery_drift_aborts(choices, monkeypatch, kind):
    if kind == "schema":
        choices["on_list"] = lambda: choices.update(definition_id=20)
    else:
        choices["on_list"] = lambda: monkeypatch.setenv("KIX_ASSET_CHOICE_FIELDS", "{}")
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_list_asset_field_choices",
            dict(class_id=4, field_path="Vendor"),
            raise_on_error=False,
        )
    assert result.is_error


async def test_text_field_is_not_a_choice_catalog(choices, monkeypatch):
    monkeypatch.setenv("KIX_ASSET_CHOICE_FIELDS", '{"4":{"Label":"Synthetic::Vendor"}}')
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_list_asset_field_choices",
            dict(class_id=4, field_path="Label"),
            raise_on_error=False,
        )
    assert result.is_error


@pytest.mark.parametrize("kind", ["binding", "target", "policy", "values"])
async def test_attribute_choice_bindings_remain_fresh(choices, monkeypatch, kind):
    if kind == "binding":
        monkeypatch.setenv("KIX_ASSET_CHOICE_FIELDS", '{"4":{"Vendor":"Other"}}')
    elif kind == "target":
        choices["on_item"] = lambda: choices.update(changed_time="2026-12-03 13:00:00")
    elif kind == "policy":
        choices["on_item"] = lambda: monkeypatch.setenv("KIX_ASSET_CHOICE_FIELDS", "{}")
    else:
        choices["on_item"] = lambda: monkeypatch.setenv("KIX_ASSET_FIELDS", "{}")
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_get_asset_attributes", {"asset_id": 1}, raise_on_error=False
        )
    assert result.is_error


async def test_approval_is_bound_to_choice_policy(choices, monkeypatch):
    from kix_mcp_server.models.asset_choices import ChoiceError

    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
    monkeypatch.setenv("KIX_WRITE_ASSET_CHOICE_FIELDS", "{}")
    with pytest.raises(ChoiceError):
        choices["store"].approve_asset_plan(plan["plan_id"], plan["sha256"])
    assert not choices["posts"]


async def test_unselected_choices_preserved_without_public_value_leak(choices, monkeypatch):
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", '{"4":["Label"]}')
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update", dict(asset_id=1, attributes={"Label": "Changed"})
            )
        ).structured_content
    assert "Vendor A" not in json.dumps(plan) and "choice_changes" not in plan
    stored = choices["store"].inspect_asset_plan(plan["plan_id"])
    assert stored["changes"] == {"Label": {"before": "Original", "after": "Changed"}}


async def test_choice_validation_uses_same_binding_rules(choices, monkeypatch):
    async with Client(create_server()) as c:
        good = (
            await c.call_tool(
                "kix_validate_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
        monkeypatch.setenv("KIX_WRITE_ASSET_CHOICE_FIELDS", "{}")
        bad = (
            await c.call_tool(
                "kix_validate_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
    assert good["ready_for_prepare"] and not bad["ready_for_prepare"]
    assert bad["issues"][0]["code"] == "choice_blocked" and not choices["posts"]


async def test_missing_choice_in_readback_leaves_pending(choices):
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update", dict(asset_id=1, attributes={"Label": "Changed"})
            )
        ).structured_content
        choices["store"].approve_asset_plan(plan["plan_id"], plan["sha256"])
        choices["after_post"] = lambda: choices["data"].pop("Vendor")
        result = await c.call_tool(
            "kix_update_asset", {k: plan[k] for k in ("plan_id", "sha256")}, raise_on_error=False
        )
    assert result.is_error and choices["posts"] == 1


async def test_choice_client_rejects_bad_page_before_request(choices):
    from kix_mcp_server.api.asset_details import AssetDetailClient
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.config import KixSettings

    client = AssetDetailClient(KixSettings())
    try:
        with pytest.raises(KixError):
            await client.list_choices("Synthetic", limit=True)
    finally:
        await client._http.aclose()


async def test_backend_false_label_is_not_accepted_as_valid_choice(choices):
    choices["items"][22]["Name"] = (
        "0"  # GeneralCatalog::ValidateValue uses Perl truthiness of name.
    )
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_prepare_asset_update",
            dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            raise_on_error=False,
        )
    assert result.is_error and not choices["posts"]


async def test_catalog_binding_time_budget_is_cooperative_and_no_post(choices, monkeypatch):
    import asyncio

    from kix_mcp_server.api.asset_details import AssetDetailClient

    original = AssetDetailClient.get_choice

    async def delayed(self, *args):
        await asyncio.sleep(0.02)
        return await original(self, *args)

    monkeypatch.setattr(AssetDetailClient, "get_choice", delayed)
    monkeypatch.setattr("kix_mcp_server.writes.asset_choices.CHOICE_BUDGET", 0.001)
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_prepare_asset_update",
            dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            raise_on_error=False,
        )
    assert result.is_error and not choices["posts"]
    assert "budget" in result.content[0].text


async def test_schema_drift_in_choice_binding_blocks_prepare(choices):
    choices["on_item"] = lambda: choices.update(definition_id=20)
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_prepare_asset_update",
            dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            raise_on_error=False,
        )
    assert result.is_error and not choices["posts"]


async def test_catalog_payload_limit_blocks_before_any_lookup():
    from kix_mcp_server.models.asset_choices import ChoiceError
    from kix_mcp_server.models.asset_schema import parse_schema
    from kix_mcp_server.models.asset_writes import AssetVersionPayload
    from kix_mcp_server.writes.asset_choices import bind_choices

    definition = [
        dict(Key=f"F{i}", Input={"Type": "GeneralCatalog", "Class": "Synthetic"}) for i in range(21)
    ]
    schema = parse_schema(dict(ClassID=4, DefinitionID=19, Version=1, Definition=definition), 4)
    payload = AssetVersionPayload(
        Name="x", DeplStateID=1, InciStateID=1, Data={f"F{i}": 11 for i in range(21)}
    )
    with pytest.raises(ChoiceError):
        await bind_choices(None, None, schema, payload, {}, {})


async def test_before_absent_value_has_no_placeholder(choices):
    choices["data"].pop("Vendor")
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
    assert plan["choice_changes"]["Vendor"]["before"]["status"] == "missing"
    assert plan["choice_changes"]["Vendor"]["before"]["item_id"] is None


async def test_same_choice_id_with_other_change_keeps_original_representation(choices):
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(
                    asset_id=1, attributes={"Vendor": {"catalog_item_id": 11}, "Label": "Changed"}
                ),
            )
        ).structured_content
    assert "Vendor" not in plan["changes"] and "choice_changes" not in plan
    from kix_mcp_server.local_files import read_private
    from kix_mcp_server.models.asset_writes import StoredAssetPlan

    stored = StoredAssetPlan.model_validate_json(
        read_private(choices["store"].path_for(plan["plan_id"]))
    )
    assert stored.proposal.payload.Data["Vendor"] == "11"


async def test_old_deleted_choice_can_be_explicitly_replaced(choices):
    choices["status"]["system/generalcatalog/11"] = 404
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(asset_id=1, attributes={"Vendor": {"catalog_item_id": 22}}),
            )
        ).structured_content
    assert plan["choice_changes"]["Vendor"]["before"]["status"] == "unavailable"


async def test_foreign_catalog_id_never_exposes_foreign_label(choices):
    choices["items"][11].update(Class="Other", Name="Foreign label")
    async with Client(create_server()) as c:
        data = (await c.call_tool("kix_get_asset_attributes", {"asset_id": 1})).structured_content
    assert data["choices"]["Vendor"]["status"] == "invalid"
    assert "Foreign label" not in json.dumps(data)


async def test_repeated_same_catalog_id_uses_one_bound_lookup(choices, monkeypatch):
    choices["definition"].append(
        dict(Key="Vendor2", Input={"Type": "GeneralCatalog", "Class": "Synthetic::Vendor"})
    )
    choices["data"]["Vendor2"] = "11"
    monkeypatch.setenv(
        "KIX_WRITE_ASSET_CHOICE_FIELDS",
        '{"4":{"Vendor":{"catalog_class":"Synthetic::Vendor","item_ids":[11,22]},"Vendor2":{"catalog_class":"Synthetic::Vendor","item_ids":[11,22]}}}',
    )
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update", dict(asset_id=1, attributes={"Label": "Changed"})
            )
        ).structured_content
    assert "choice_changes" not in plan
    assert sum(r.url.path.endswith("/generalcatalog/11") for r in choices["requests"]) == 1


async def test_cached_before_label_reused_only_for_same_catalog(choices, monkeypatch):
    choices["definition"].append(
        dict(Key="Vendor2", Input={"Type": "GeneralCatalog", "Class": "Synthetic::Vendor"})
    )
    choices["data"]["Vendor2"] = "22"
    monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", '{"4":["Vendor","Vendor2"]}')
    monkeypatch.setenv(
        "KIX_WRITE_ASSET_CHOICE_FIELDS",
        '{"4":{"Vendor":{"catalog_class":"Synthetic::Vendor","item_ids":[11,22]},"Vendor2":{"catalog_class":"Synthetic::Vendor","item_ids":[11,22]}}}',
    )
    async with Client(create_server()) as c:
        plan = (
            await c.call_tool(
                "kix_prepare_asset_update",
                dict(
                    asset_id=1,
                    attributes={
                        "Vendor": {"catalog_item_id": 22},
                        "Vendor2": {"catalog_item_id": 11},
                    },
                ),
            )
        ).structured_content
    assert plan["choice_changes"]["Vendor2"]["before"]["name"] == "Vendor B"
