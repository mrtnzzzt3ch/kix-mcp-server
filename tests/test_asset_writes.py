"""Independently approved asset creation/update; preserve unselected supported values."""

import copy
import json

import httpx
import pytest
from fastmcp import Client
from test_asset_details import ASSET, DATA, DEFINITION, FIELDS

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.server import create_server

CREATE = dict(
    class_id=4,
    name="Synthetic created",
    deployment_state_id=16,
    incident_state_id=1,
    attributes={"General.Vendor": "New vendor", "Warranty.FirstUsage": "2026-11-28"},
)
UPDATE = dict(asset_id=1, attributes={"General.Vendor": "Updated vendor"})


async def test_asset_write_tools_discovered_but_disabled():
    async with Client(create_server()) as c:
        names = {t.name for t in await c.list_tools()}
        assert {
            "kix_prepare_asset",
            "kix_create_asset",
            "kix_prepare_asset_update",
            "kix_update_asset",
        } <= names
        for tool, args in [
            ("kix_prepare_asset", CREATE),
            ("kix_prepare_asset_update", UPDATE),
            ("kix_create_asset", {"plan_id": "a" * 32, "sha256": "b" * 64}),
            ("kix_update_asset", {"plan_id": "a" * 32, "sha256": "b" * 64}),
        ]:
            r = await c.call_tool(tool, args, raise_on_error=False)
            assert r.is_error and "disabled locally" in r.content[0].text


@pytest.fixture
def asset_write(monkeypatch):
    config = {
        "ENABLED": "true",
        "ASSET_CREATE_ENABLED": "true",
        "ASSET_UPDATE_ENABLED": "true",
        "BASE_URL": "https://example.invalid/api/v1",
        "USERNAME": "writer",
        "PASSWORD": "synthetic",
        "ASSET_FIELDS": json.dumps({"4": FIELDS}),
        "ASSET_DEPLOYMENT_STATE_IDS": "[16]",
        "ASSET_INCIDENT_STATE_IDS": "[1,2]",
    }
    for k, v in config.items():
        monkeypatch.setenv("KIX_WRITE_" + k, v)
    state = dict(
        requests=[],
        asset=ASSET.copy(),
        data=copy.deepcopy(DATA),
        definition=copy.deepcopy(DEFINITION),
        definition_id=19,
        version_definition_id=19,
        version_id=7,
        post_status=201,
        post_count=0,
        return_id=8,
        after={},
        post_payload=None,
    )

    def handler(r):
        state["requests"].append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        schema = dict(
            ClassID=4,
            DefinitionID=state["definition_id"],
            Version=3,
            Definition=state["definition"],
        )
        if r.method == "POST":
            state["post_count"] += 1
            state["post_payload"] = json.loads(r.content)
            if state["post_status"] == "timeout":
                raise httpx.ReadTimeout("synthetic", request=r)
            if r.url.path == "/api/v1/cmdb/configitems":
                item = state["post_payload"]["ConfigItem"]
                v = item["Version"]
                state["asset"] = ASSET | {"ConfigItemID": 2, "Number": "0002"}
                result = {"ConfigItemID": state.get("create_id", 2)}
            else:
                assert r.url.path == "/api/v1/cmdb/configitems/1/versions"
                v = state["post_payload"]["ConfigItemVersion"]
                result = {"VersionID": state["return_id"]}
            state["asset"].update(
                Name=v["Name"],
                CurDeplStateID=v["DeplStateID"],
                CurInciStateID=v["InciStateID"],
                LastVersionID=state["version_id"] if state.get("reuse_version") else 8,
            )
            state["asset"].update(state["after"])
            state["version_id"] = state["asset"]["LastVersionID"]
            state["data"] = v["Data"]
            state["data"].update(state.get("data_after", {}))
            return httpx.Response(state["post_status"], json=result)
        assert r.method == "GET"
        if r.url.path.endswith("/definitions"):
            if state.get("on_schema"):
                state["on_schema"]()
            return httpx.Response(200, json={"ConfigItemClassDefinition": [schema]})
        if "/versions/" in r.url.path:
            a = state["asset"]
            schema = schema | {"DefinitionID": state["version_definition_id"]}
            return httpx.Response(
                200,
                json={
                    "ConfigItemVersion": dict(
                        ConfigItemID=a["ConfigItemID"],
                        ClassID=4,
                        VersionID=state["version_id"],
                        Name=a["Name"],
                        DeplStateID=a["CurDeplStateID"],
                        InciStateID=a["CurInciStateID"],
                        Data=state["data"],
                        Definition=schema,
                    )
                },
            )
        return httpx.Response(200, json={"ConfigItem": state["asset"]})

    from kix_mcp_server.api.asset_details import AssetDetailClient

    monkeypatch.setattr(
        "kix_mcp_server.writes.asset_ops.AssetDetailClient",
        lambda s: AssetDetailClient(s, transport=httpx.MockTransport(handler)),
    )
    return state


def ids(plan):
    return {k: plan[k] for k in ("plan_id", "sha256")}


async def make_plan(client, operation="update"):
    return (
        await client.call_tool(
            "kix_prepare_asset" if operation == "create" else "kix_prepare_asset_update",
            CREATE if operation == "create" else UPDATE,
        )
    ).structured_content


@pytest.mark.parametrize("operation", ["create", "update"])
async def test_asset_write_preview_approval_execution_and_cached_receipt(asset_write, operation):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    async with Client(create_server()) as c:
        p = await make_plan(c, operation)
        assert asset_write["post_count"] == 0 and "hidden-value" not in json.dumps(p)
        assert p["changes"]["General.Vendor"]["after"] == (
            "New vendor" if operation == "create" else "Updated vendor"
        )
        approve_asset_plan(**ids(p))
        name = "kix_create_asset" if operation == "create" else "kix_update_asset"
        result = (await c.call_tool(name, ids(p))).structured_content
        count = len(asset_write["requests"])
        replay = (await c.call_tool(name, ids(p))).structured_content
    assert not result["replayed"] and replay["replayed"] and asset_write["post_count"] == 1
    assert len(asset_write["requests"]) == count and result["version_id"] == 8
    if operation == "update":
        assert asset_write["data"]["General"]["Secret"] == "hidden-value"


@pytest.mark.parametrize("operation", ["create", "update"])
async def test_asset_writes_require_independent_approval(asset_write, operation):
    async with Client(create_server()) as c:
        p = await make_plan(c, operation)
        name = "kix_create_asset" if operation == "create" else "kix_update_asset"
        assert (await c.call_tool(name, ids(p), raise_on_error=False)).is_error
    assert asset_write["post_count"] == 0


@pytest.mark.parametrize(
    "attributes",
    [
        {"General.Secret": "leak"},
        {"General.Model": None},
        {"Warranty.FirstUsage": "2026-02-30"},
        {"Network.FQDN": "scalar-not-list"},
        {"General.Model": "bad\x00value"},
        {},
    ],
)
async def test_invalid_or_unapproved_changes_never_post(asset_write, attributes):
    async with Client(create_server()) as c:
        assert (
            await c.call_tool(
                "kix_prepare_asset_update",
                UPDATE | {"attributes": attributes},
                raise_on_error=False,
            )
        ).is_error
    assert asset_write["post_count"] == 0


async def test_missing_creation_required_date_is_rejected(asset_write):
    async with Client(create_server()) as c:
        assert (
            await c.call_tool(
                "kix_prepare_asset",
                CREATE | {"attributes": {"General.Vendor": "New"}},
                raise_on_error=False,
            )
        ).is_error
    assert not asset_write["post_count"]


async def test_nonempty_complex_existing_data_blocks_update(asset_write):
    asset_write["data"]["General"]["Attachment"] = [{"Content": "never-forward"}]
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_prepare_asset_update", UPDATE, raise_on_error=False)
    assert r.is_error and not asset_write["post_count"] and "never-forward" not in str(r.content)


async def test_implicit_definition_migration_is_blocked(asset_write):
    asset_write["version_definition_id"] = 9
    async with Client(create_server()) as c:
        assert (
            await c.call_tool("kix_prepare_asset_update", UPDATE, raise_on_error=False)
        ).is_error
    assert not asset_write["post_count"]


@pytest.mark.parametrize("failure", ["timeout", 403, 500, "mismatch"])
async def test_uncertain_asset_write_blocks_retries_and_other_plans(asset_write, failure):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    async with Client(create_server()) as c:
        first = await make_plan(c)
        second = await make_plan(c)
        for p in (first, second):
            approve_asset_plan(**ids(p))
        if failure == "mismatch":
            asset_write["after"] = {"Name": "unexpected"}
        else:
            asset_write["post_status"] = failure
        for p in (first, first, second):
            assert (await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)).is_error
    assert asset_write["post_count"] == 1


async def test_stale_asset_prevents_write(asset_write):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    async with Client(create_server()) as c:
        p = await make_plan(c)
        approve_asset_plan(**ids(p))
        asset_write["data"]["General"]["Secret"] = "changed unselected data"
        assert (await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)).is_error
    assert not asset_write["post_count"]


async def test_state_only_update_accepts_http_200(asset_write):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    asset_write["post_status"] = 200
    async with Client(create_server()) as c:
        p = (
            await c.call_tool("kix_prepare_asset_update", {"asset_id": 1, "incident_state_id": 2})
        ).structured_content
        approve_asset_plan(**ids(p))
        assert not (await c.call_tool("kix_update_asset", ids(p))).is_error


async def test_boolean_status_allowlist_is_rejected_before_network(asset_write, monkeypatch):
    monkeypatch.setenv("KIX_WRITE_ASSET_INCIDENT_STATE_IDS", "[true]")
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_prepare_asset", CREATE, raise_on_error=False)
    assert r.is_error and not asset_write["requests"]


async def test_unsupported_required_field_blocks_creation_before_post(asset_write):
    asset_write["definition"][0]["Sub"].append(
        {
            "Key": "MandatoryReference",
            "Name": "Mandatory",
            "Input": {"Type": "GeneralCatalog", "Required": 1},
            "CountMin": 1,
            "CountMax": 1,
        }
    )
    async with Client(create_server()) as c:
        r = await c.call_tool("kix_prepare_asset", CREATE, raise_on_error=False)
    assert r.is_error and not asset_write["post_count"]


async def test_revoked_approval_during_preflight_prevents_write(asset_write, monkeypatch):
    from kix_mcp_server.writes import asset_ops, asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
        asset_store.approve_asset_plan(**ids(p))
        original = asset_ops.AssetDetailClient

        def factory(config):
            obj = original(config)
            get = obj.get_schema

            async def revoke(class_id):
                schema = await get(class_id)
                (asset_store.DIRECTORY / f"{p['plan_id']}.approval.json").unlink()
                return schema

            obj.get_schema = revoke
            return obj

        monkeypatch.setattr(asset_ops, "AssetDetailClient", factory)
        r = await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)
    assert r.is_error and asset_write["post_count"] == 0


async def test_corrupted_receipt_binding_is_not_returned_as_success(asset_write):
    from kix_mcp_server.writes import asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
        asset_store.approve_asset_plan(**ids(p))
        await c.call_tool("kix_update_asset", ids(p))
        path = asset_store.path_for(p["plan_id"])
        saved = json.loads(path.read_text())
        saved["asset_id"] = 9
        saved["receipt"]["asset_id"] = 9
        path.write_text(json.dumps(saved))
        r = await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)
    assert r.is_error


async def test_existing_empty_text_values_are_preserved_logically(asset_write):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    asset_write["data"]["General"]["Model"] = None
    async with Client(create_server()) as c:
        p = await make_plan(c)
        approve_asset_plan(**ids(p))
        assert not (await c.call_tool("kix_update_asset", ids(p))).is_error


async def test_clearing_an_already_empty_field_is_a_noop(asset_write):
    asset_write["data"]["General"]["Model"] = None
    async with Client(create_server()) as c:
        r = await c.call_tool(
            "kix_prepare_asset_update",
            {"asset_id": 1, "attributes": {"General.Model": ""}},
            raise_on_error=False,
        )
    assert r.is_error and "already has the proposed values" in r.content[0].text
    assert not asset_write["post_count"]


@pytest.mark.parametrize("kind", ["name", "status", "timestamp"])
async def test_bad_asset_inputs_or_missing_change_timestamp_prevent_post(asset_write, kind):
    async with Client(create_server()) as c:
        if kind == "timestamp":
            asset_write["asset"]["ChangeTime"] = None
            tool, args = "kix_prepare_asset_update", UPDATE
        else:
            tool = "kix_prepare_asset"
            args = CREATE | (
                {"name": "bad\nname"} if kind == "name" else {"deployment_state_id": 99}
            )
        assert (await c.call_tool(tool, args, raise_on_error=False)).is_error
    assert not asset_write["post_count"]


@pytest.mark.parametrize("created", [True, False])
async def test_asset_plan_cannot_be_executed_by_the_other_operation(asset_write, created):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    async with Client(create_server()) as c:
        p = await make_plan(c, "create" if created else "update")
        approve_asset_plan(**ids(p))
        tool = "kix_update_asset" if created else "kix_create_asset"
        assert (await c.call_tool(tool, ids(p), raise_on_error=False)).is_error
    assert not asset_write["post_count"]


@pytest.mark.parametrize("kind", ["hash", "writer", "fields", "status", "expired", "disabled"])
async def test_asset_approval_rechecks_bindings_and_local_policies(asset_write, monkeypatch, kind):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.writes import asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
    if kind == "hash":
        p["sha256"] = "0" * 64
    elif kind == "writer":
        monkeypatch.setenv("KIX_WRITE_USERNAME", "other")
    elif kind == "fields":
        monkeypatch.setenv("KIX_WRITE_ASSET_FIELDS", json.dumps({"4": ["General.Vendor"]}))
    elif kind == "status":
        monkeypatch.setenv("KIX_WRITE_ASSET_DEPLOYMENT_STATE_IDS", "[]")
    elif kind == "expired":
        monkeypatch.setattr(asset_store.time, "time", lambda: p["expires_at"])
    else:
        monkeypatch.setenv("KIX_WRITE_ASSET_UPDATE_ENABLED", "false")
    with pytest.raises(KixError):
        asset_store.approve_asset_plan(**ids(p))
    assert not asset_write["post_count"]


@pytest.mark.parametrize("change", ["expiry", "password", "approval", "schema"])
async def test_asset_preflight_rechecks_expiry_configuration_approval_and_schema(
    asset_write, monkeypatch, change
):
    from kix_mcp_server.writes import asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
        asset_store.approve_asset_plan(**ids(p))
        if change == "expiry":
            asset_write["on_schema"] = lambda: monkeypatch.setattr(
                asset_store.time, "time", lambda: p["expires_at"]
            )
        elif change == "password":
            asset_write["on_schema"] = lambda: monkeypatch.setenv(
                "KIX_WRITE_PASSWORD", "new synthetic password"
            )
        elif change == "schema":
            asset_write["definition"][0]["Sub"][0]["Name"] = "Changed label"
        else:
            path = asset_store.DIRECTORY / f"{p['plan_id']}.approval.json"
            asset_write["on_schema"] = lambda: path.write_text(
                json.dumps({"plan_id": p["plan_id"], "sha256": "0" * 64})
            )
        assert (await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)).is_error
    assert not asset_write["post_count"]


async def test_wrong_approval_and_missing_cached_receipt_fail_closed(asset_write):
    from kix_mcp_server.writes import asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
        asset_store.approve_asset_plan(**ids(p))
        path = asset_store.DIRECTORY / f"{p['plan_id']}.approval.json"
        original = path.read_text()
        path.write_text(json.dumps({"plan_id": p["plan_id"], "sha256": "0" * 64}))
        assert (await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)).is_error
        path.write_text(original)
        await c.call_tool("kix_update_asset", ids(p))
        with pytest.raises(KixError):
            asset_store.approve_asset_plan(**ids(p))
        path = asset_store.path_for(p["plan_id"])
        raw = json.loads(path.read_text())
        raw["receipt"] = None
        path.write_text(json.dumps(raw))
        assert (await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)).is_error
    assert asset_write["post_count"] == 1


@pytest.mark.parametrize("operation", ["create", "update"])
@pytest.mark.parametrize("value", [None, True, 0, "8"])
async def test_invalid_write_response_identifiers_leave_pending(asset_write, operation, value):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    if operation == "create":
        asset_write["create_id"] = value
    else:
        asset_write["return_id"] = value
    async with Client(create_server()) as c:
        p = await make_plan(c, operation)
        approve_asset_plan(**ids(p))
        name = "kix_create_asset" if operation == "create" else "kix_update_asset"
        for _ in range(2):
            assert (await c.call_tool(name, ids(p), raise_on_error=False)).is_error
    assert asset_write["post_count"] == 1


async def test_pending_creation_blocks_replacement_plans_for_the_class(asset_write):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    async with Client(create_server()) as c:
        p = await make_plan(c, "create")
        approve_asset_plan(**ids(p))
        asset_write["post_status"] = "timeout"
        assert (await c.call_tool("kix_create_asset", ids(p), raise_on_error=False)).is_error
        assert (
            await c.call_tool(
                "kix_prepare_asset", CREATE | {"name": "Another"}, raise_on_error=False
            )
        ).is_error
    assert asset_write["post_count"] == 1


async def test_incident_only_update_can_reuse_existing_version_id(asset_write):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    asset_write.update(post_status=200, return_id=7, reuse_version=True)
    async with Client(create_server()) as c:
        p = (
            await c.call_tool("kix_prepare_asset_update", {"asset_id": 1, "incident_state_id": 2})
        ).structured_content
        approve_asset_plan(**ids(p))
        r = (await c.call_tool("kix_update_asset", ids(p))).structured_content
    assert r["version_id"] == 7 and asset_write["post_count"] == 1


async def test_concurrent_asset_plans_share_a_local_target_lock(asset_write, monkeypatch):
    import asyncio

    from fastmcp.exceptions import ToolError

    from kix_mcp_server.tools.asset_writes import kix_update_asset
    from kix_mcp_server.writes import asset_ops, asset_store

    async with Client(create_server()) as c:
        first = await make_plan(c)
        second = await make_plan(c)
    for p in (first, second):
        asset_store.approve_asset_plan(**ids(p))
    original = asset_ops.AssetDetailClient
    entered = asyncio.Event()
    release = asyncio.Event()

    def factory(config):
        obj = original(config)
        get = obj.get_schema

        async def wait(class_id):
            entered.set()
            await release.wait()
            return await get(class_id)

        obj.get_schema = wait
        return obj

    monkeypatch.setattr(asset_ops, "AssetDetailClient", factory)
    task = asyncio.create_task(kix_update_asset(**ids(first)))
    try:
        await asyncio.wait_for(entered.wait(), timeout=2)
        with pytest.raises(ToolError, match="holds this lock"):
            await kix_update_asset(**ids(second))
    finally:
        release.set()
        await task
    assert asset_write["post_count"] == 1


async def test_asset_cli_show_approve_and_module_never_expose_preserved_data(
    asset_write, monkeypatch, capsys
):
    import runpy
    import sys

    from kix_mcp_server.writes import asset_cli

    async with Client(create_server()) as c:
        p = await make_plan(c)
    count = len(asset_write["requests"])
    assert asset_cli.main(["show", "--plan-id", p["plan_id"]]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["changes"]["General.Vendor"]["before"] == "Synthetic Inc"
    assert "hidden-value" not in json.dumps(shown) and "payload" not in shown
    assert asset_cli.main(["approve", "--plan-id", p["plan_id"], "--sha256", "0" * 64]) == 2
    assert asset_cli.main(["approve", "--plan-id", p["plan_id"], "--sha256", p["sha256"]]) == 0
    assert len(asset_write["requests"]) == count
    monkeypatch.setattr(sys, "argv", ["kix-asset-write", "--help"])
    with pytest.warns(RuntimeWarning), pytest.raises(SystemExit) as error:
        runpy.run_module("kix_mcp_server.writes.asset_cli", run_name="__main__")
    assert error.value.code == 0


async def test_asset_store_identity_and_size_guards(asset_write):
    from kix_mcp_server.models.asset_writes import AssetProposal
    from kix_mcp_server.writes import asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
    path = asset_store.path_for(p["plan_id"])
    original = path.read_text()
    raw = json.loads(original)
    proposal = AssetProposal.model_validate_json(json.dumps(raw["proposal"]))
    oversized = proposal.model_copy(
        update={"changes": {"Big": {"before": None, "after": "x" * 61000}}}
    )
    with pytest.raises(KixError, match="storage limit"):
        asset_store.persist(oversized)
    raw["proposal"]["plan_id"] = "a" * 32
    path.write_text(json.dumps(raw))
    with pytest.raises(KixError, match="ID does not match"):
        asset_store.inspect_asset_plan(p["plan_id"])


async def test_asset_version_payload_size_is_bounded_before_post(asset_write):
    from kix_mcp_server.models.asset_schema import parse_schema
    from kix_mcp_server.writes.asset_ops import proposed_version

    definition = [
        dict(Key=f"Field{i}", Name="Field", Input={"Type": "Text"}, CountMax=1) for i in range(10)
    ]
    schema = parse_schema(dict(ClassID=4, DefinitionID=19, Version=3, Definition=definition), 4)
    values = {f"Field{i}": "x" * 2000 for i in range(10)}
    with pytest.raises(KixError, match="data exceeds"):
        proposed_version(
            schema,
            tuple(values),
            old={},
            attributes=values,
            name="Synthetic",
            deployment_state_id=16,
            incident_state_id=1,
        )


@pytest.mark.parametrize("failure_at", [0, 1, 2, 3])
async def test_storage_failure_never_blindly_retries_a_sent_asset_write(
    asset_write, monkeypatch, failure_at
):
    from kix_mcp_server.writes import asset_ops, asset_store

    async with Client(create_server()) as c:
        p = await make_plan(c)
        asset_store.approve_asset_plan(**ids(p))
        save = asset_ops.save_journal
        calls = [0]

        def fail(path, value):
            n = calls[0]
            calls[0] += 1
            if n == failure_at:
                raise OSError("synthetic storage failure")
            save(path, value)

        monkeypatch.setattr(asset_ops, "save_journal", fail)
        r = await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)
        assert r.is_error
        if failure_at >= 2:
            assert (await c.call_tool("kix_update_asset", ids(p), raise_on_error=False)).is_error
    assert asset_write["post_count"] == (1 if failure_at >= 2 else 0)


@pytest.mark.parametrize("change", ["unset", "narrow"])
async def test_native_shared_cmdb_plan_requires_original_writer_policy(
    asset_write, monkeypatch, tmp_path, change
):
    from kix_mcp_server.writes import asset_ops, asset_store

    profile = tmp_path / "cmdb.json"
    content = {
        "schema_version": 1,
        "base_url": "https://example.invalid/api/v1",
        "classes": {"4": {"fields": {path: {"write": True} for path in FIELDS}}},
        "deployment_state_ids": [16],
        "incident_state_ids": [1, 2],
    }
    profile.write_text(json.dumps(content))
    profile.chmod(0o600)
    monkeypatch.setenv("KIX_CMDB_PROFILE", str(profile))
    plan = await asset_ops.prepare_asset(**CREATE)
    if change == "unset":
        monkeypatch.delenv("KIX_CMDB_PROFILE")
    else:
        content["incident_state_ids"] = [1]
        profile.write_text(json.dumps(content))
    with pytest.raises(KixError, match="original CMDB write policy"):
        asset_store.approve_asset_plan(plan["plan_id"], plan["sha256"])
    assert asset_write["post_count"] == 0
