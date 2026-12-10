"""Installed core only: synthetic STDIO and independent asset CLI on POSIX hosts."""

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from importlib.util import find_spec
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from kix_mcp_server.models.asset_schema import fingerprint, parse_schema
from kix_mcp_server.models.asset_writes import AssetProposal
from kix_mcp_server.writes import asset_ops, asset_store

# CI invokes this with an independently installed core runtime, no dev packages.
assert find_spec("pytest") is None
assert find_spec("kix_systemanalyse_adapter") is None

SCHEMA = dict(
    ClassID=4,
    DefinitionID=19,
    Version=1,
    Definition=[
        dict(Key="Vendor", Name="Vendor", Input=dict(Type="Text"), CountMax=1, Searchable=1),
        dict(Key="Category", Input=dict(Type="GeneralCatalog", Class="Synthetic::Category")),
    ],
)
CHILD = r"""
import httpx
from kix_mcp_server.api.asset_catalogs import AssetCatalogClient
from kix_mcp_server.api.asset_details import AssetDetailClient
from kix_mcp_server.api.asset_identity import AssetIdentityClient
from kix_mcp_server.server import main
import kix_mcp_server.tools.asset_catalogs as catalogs
import kix_mcp_server.tools.asset_details as details
import kix_mcp_server.tools.asset_choices as choices
import kix_mcp_server.tools.asset_identity as identity
import kix_mcp_server.writes.asset_ops as ops
import json, os

async def forbidden(*args, **kwargs):
    raise AssertionError("Real network is forbidden in native runtime verification")
httpx.AsyncHTTPTransport.handle_async_request = forbidden

def handler(r):
    if r.url.path.endswith('/auth'):
        return httpx.Response(201, json={'Token':'synthetic'})
    if r.method == 'DELETE':
        return httpx.Response(204)
    assert r.method == 'GET'
    if r.url.path.endswith('/definitions'):
        definition = json.loads(os.environ['SYNTHETIC_SCHEMA'])
        return httpx.Response(200, json={'ConfigItemClassDefinition':[definition]})
    asset = dict(ConfigItemID=1, ClassID=4, Number='0001', Name='Synthetic',
                 LastVersionID=7, ChangeTime='2026-12-03 12:00:00')
    if r.url.path.endswith('/versions/7'):
        definition = json.loads(os.environ['SYNTHETIC_SCHEMA'])
        version = dict(ConfigItemID=1,ClassID=4,VersionID=7,
                       Data={'Vendor':'Synthetic','Category':'11'},
                       Definition=definition)
        return httpx.Response(200,json={'ConfigItemVersion':version})
    if r.url.path.endswith('/configitems'):
        terms = json.loads(r.url.params.get('search', '{}')).get('ConfigItem', {}).get('AND', [])
        for term in terms:
            if term['Field'] == 'Number':
                assert type(term['Value']) is str and term['Value'] == '0001'
        return httpx.Response(200,json={'ConfigItem':[asset]})
    if r.url.path.endswith('/configitems/1'):
        return httpx.Response(200,json={'ConfigItem':asset})
    item = dict(ItemID=11, Class='Synthetic::Category', Name='Category A', ValidID=1)
    if r.url.path.endswith('/generalcatalog/11'):
        return httpx.Response(200,json={'GeneralCatalogItem':item})
    if r.url.path.endswith('/generalcatalog'):
        return httpx.Response(200,json={'GeneralCatalogItem':[item]})
    assert r.url.path.endswith('/classes')
    return httpx.Response(200, json={'ConfigItemClass':[{'ID':4,'Name':'Computer','ValidID':1}]})

catalogs.AssetCatalogClient = lambda s: AssetCatalogClient(
    s, transport=httpx.MockTransport(handler))
choices.AssetDetailClient = lambda s: AssetDetailClient(s, transport=httpx.MockTransport(handler))
details.AssetDetailClient = lambda s: AssetDetailClient(s, transport=httpx.MockTransport(handler))
identity.AssetIdentityClient = lambda s: AssetIdentityClient(
    s, transport=httpx.MockTransport(handler))
ops.AssetDetailClient = lambda s: AssetDetailClient(s, transport=httpx.MockTransport(handler))
main()
"""


async def check_stdio(root, env):
    transport = StdioTransport(
        command=sys.executable,
        args=["-c", CHILD],
        cwd=str(root),
        env=env,
        keep_alive=False,
    )
    async with Client(transport, timeout=30) as client:
        names = {t.name for t in await client.list_tools()}
        assert "kix_list_asset_classes" in names and "kix_validate_asset" in names
        assert not any("approve" in n for n in names)
        assert not (await client.call_tool("server_info", {})).is_error
        page = (await client.call_tool("kix_list_asset_classes", {})).structured_content
        assert page["entries"][0]["id"] == 4
        schema = (
            await client.call_tool("kix_get_asset_schema", {"class_id": 4})
        ).structured_content
        assert schema["fields"][0]["path"] == "Vendor"
        report = (await client.call_tool("kix_validate_asset", {"class_id": 4})).structured_content
        assert report["checked"] and not report["ready_for_prepare"]
        assert len(report["issues"]) == 3
        found = (
            await client.call_tool(
                "kix_identify_asset", {"class_id": 4, "identifiers": {"Vendor": "Synthetic"}}
            )
        ).structured_content
        assert found["status"] == "one_visible_candidate"
        assert found["candidates"][0]["comparisons"]["Vendor"]["value"] == "Synthetic"
        tool = next(
            t for t in await client.list_tools() if t.name == "kix_identify_asset_by_number"
        )
        assert tool.inputSchema["properties"]["asset_number"]["type"] == "string"
        assert "asset_number" in tool.inputSchema["required"]
        numbered = (
            await client.call_tool(
                "kix_identify_asset_by_number", {"class_id": 4, "asset_number": "0001"}
            )
        ).structured_content
        assert numbered["status"] == "one_visible_candidate"
        assert numbered["candidates"][0]["asset_number"] == "0001"
        assert (
            await client.call_tool(
                "kix_identify_asset_by_number",
                {"class_id": 4, "asset_number": 1},
                raise_on_error=False,
            )
        ).is_error
        page = (
            await client.call_tool(
                "kix_list_asset_field_choices", {"class_id": 4, "field_path": "Category"}
            )
        ).structured_content
        assert page["entries"][0]["item_id"] == 11
        proposal = (
            await client.call_tool(
                "kix_prepare_asset",
                {
                    "class_id": 4,
                    "name": "Synthetic choice",
                    "deployment_state_id": 16,
                    "incident_state_id": 1,
                    "attributes": {"Category": {"catalog_item_id": 11}},
                },
            )
        ).structured_content
        assert proposal["choice_changes"]["Category"]["after"]["name"] == "Category A"
        return proposal


def check_cli(root, env):
    schema = parse_schema(SCHEMA, 4)
    payload = asset_ops.proposed_version(
        schema,
        ("Vendor", "Category"),
        old={},
        attributes={"Vendor": "Synthetic"},
        name="Synthetic",
        deployment_state_id=16,
        incident_state_id=1,
    )
    proposal = AssetProposal(
        operation="create_asset",
        plan_id="a" * 32,
        target_url="https://example.invalid/api/v1",
        writer_login="writer",
        expires_at=int(time.time()) + 900,
        class_id=4,
        definition_id=19,
        schema_hash=schema.fingerprint,
        allowed_fields=("Vendor", "Category"),
        payload=payload,
        changes={"Vendor": {"before": None, "after": "Synthetic"}},
    )
    original = Path.cwd()
    try:
        os.chdir(root)
        preview = asset_store.persist(proposal)
    finally:
        os.chdir(original)
    prefix = [sys.executable, "-m", "kix_mcp_server.writes.asset_cli"]
    for args in (
        ["show", "--plan-id", proposal.plan_id],
        ["approve", "--plan-id", proposal.plan_id, "--sha256", preview["sha256"]],
    ):
        result = subprocess.run(
            prefix + args, cwd=root, env=env, capture_output=True, text=True, timeout=20
        )
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)["plan_id"] == proposal.plan_id
    saved = root / ".kix-mcp-writes/assets" / f"{proposal.plan_id}.json"
    assert saved.stat().st_mode & 0o777 == 0o600
    assert fingerprint(proposal.model_dump(mode="json")) == preview["sha256"]


with tempfile.TemporaryDirectory(prefix="kix-native-") as temporary:
    root = Path(temporary).resolve()
    root.chmod(0o700)
    env = {k: v for k, v in os.environ.items() if not k.startswith("KIX_")}
    env.update(KIX_MCP_MODULES='["assets","asset_create"]', SYNTHETIC_SCHEMA=json.dumps(SCHEMA))
    config = dict(
        KIX_BASE_URL="https://example.invalid/api/v1",
        KIX_USERNAME="reader",
        KIX_PASSWORD="synthetic",
        KIX_WRITE_ENABLED="true",
        KIX_WRITE_ASSET_CREATE_ENABLED="true",
        KIX_WRITE_BASE_URL="https://example.invalid/api/v1",
        KIX_WRITE_USERNAME="writer",
        KIX_WRITE_PASSWORD="synthetic",
    )
    # Synthetic operator configuration outside checkout, consumed using fixed cwd.
    for filename, values in (
        (".env", {k: v for k, v in config.items() if not k.startswith("KIX_WRITE_")}),
        (".env.write", {k: v for k, v in config.items() if k.startswith("KIX_WRITE_")}),
    ):
        path = root / filename
        path.touch(mode=0o600)
        path.write_text("\n".join(f"{k}={v}" for k, v in values.items()) + "\n")
    profile = root / "cmdb.json"
    profile.touch(mode=0o600)
    profile.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "base_url": config["KIX_BASE_URL"],
                "discovery": True,
                "classes": {
                    "4": {
                        "schema": True,
                        "fields": {
                            "Vendor": {"read": True, "identify": True, "write": True},
                            "Category": {
                                "read": True,
                                "list_choices": True,
                                "catalog": "Synthetic::Category",
                                "write": True,
                                "item_ids": [11],
                            },
                        },
                    }
                },
                "deployment_state_ids": [16],
                "incident_state_ids": [1],
            }
        )
    )
    env["KIX_CMDB_PROFILE"] = str(profile)
    checked = subprocess.run(
        [str(Path(sys.executable).with_name("kix-cmdb")), "check-profile", str(profile)],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert checked.returncode == 0, checked.stderr
    assert json.loads(checked.stdout) == {"valid": True, "class_count": 1}
    offline = subprocess.run(
        [str(Path(sys.executable).with_name("kix-cmdb")), "check-setup"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert offline.returncode == 0, offline.stderr
    setup = json.loads(offline.stdout)
    assert setup["status"] == "local_ready" and setup["profile"]["class_count"] == 1
    assert setup["connection"]["status"] == "not_checked"
    proposal = asyncio.run(check_stdio(root, env))
    for args in (
        ["show", "--plan-id", proposal["plan_id"]],
        ["approve", "--plan-id", proposal["plan_id"], "--sha256", proposal["sha256"]],
    ):
        result = subprocess.run(
            [sys.executable, "-m", "kix_mcp_server.writes.asset_cli"] + args,
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert result.returncode == 0, result.stderr
        assert "Category A" in result.stdout
    check_cli(root, env)
print(
    "Native installed core: STDIO discovery/calls and independent CLI approval passed; "
    "synthetic, no KIX."
)
