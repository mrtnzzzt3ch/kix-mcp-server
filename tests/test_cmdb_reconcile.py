"""Read-only explicitly bound asset reconciliation; no writer or speculative search."""

import copy
import hashlib
import json
import stat

import httpx
import pytest
from test_cmdb_intake import manifest

from kix_mcp_server.api.asset_details import AssetDetailClient
from kix_mcp_server.cmdb_intake import IntakeError, main
from kix_mcp_server.cmdb_reconcile import compare_manifest, public_summary


def binding(raw):
    return dict(
        binding_version=1,
        manifest_sha256=hashlib.sha256(raw).hexdigest(),
        subject=manifest()["subject"],
        target_url="https://example.invalid/api/v1",
        asset_id=2,
        asset_number="0002",
        class_id=4,
        fields=dict(
            model="General.Model",
            purpose="General.Purpose",
            operating_system="General.OS",
            firmware_version="General.Firmware",
        ),
    )


@pytest.fixture
def backend(monkeypatch):
    fields = [
        dict(Key=k, Name=k, Input=dict(Type="Text"), CountMax=1)
        for k in ("Model", "Purpose", "OS", "Firmware")
    ]
    definition = dict(
        ClassID=4,
        DefinitionID=19,
        Version=3,
        Definition=[dict(Key="General", Input=dict(Type="Dummy"), CountMax=1, Sub=fields)],
    )
    asset = dict(ConfigItemID=2, Number="0002", Name="PRIVATE-asset", ClassID=4, LastVersionID=3)
    version = dict(
        ConfigItemID=2,
        ClassID=4,
        VersionID=3,
        Name="PRIVATE-asset",
        Data=dict(
            General=dict(Model="PRIVATE-current", Purpose="", OS="PRIVATE-os", Firmware="old")
        ),
        Definition=definition,
    )
    state = dict(
        requests=[],
        status={},
        asset=asset,
        version=version,
        definitions=[definition],
        drift=False,
        reads=0,
    )

    def handler(r):
        state["requests"].append(r)
        route = r.url.path.removeprefix("/api/v1/")
        if route == "auth":
            return httpx.Response(201, json=dict(Token="synthetic"))
        if route == "session":
            return httpx.Response(204)
        assert r.method == "GET"
        if route in state["status"]:
            return httpx.Response(state["status"][route], json={})
        if route == "cmdb/configitems/2":
            state["reads"] += 1
            data = dict(
                ConfigItem=state["asset"]
                | (dict(LastVersionID=9) if state["drift"] and state["reads"] > 1 else {})
            )
        elif route == "cmdb/configitems/2/versions/3":
            data = dict(ConfigItemVersion=state["version"])
        else:
            assert route == "system/cmdb/classes/4/definitions"
            data = dict(ConfigItemClassDefinition=state["definitions"])
        return httpx.Response(200, json=data)

    monkeypatch.setattr(
        "kix_mcp_server.cmdb_reconcile.AssetDetailClient",
        lambda s: AssetDetailClient(s, transport=httpx.MockTransport(handler)),
    )
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1",
        USERNAME="reader",
        PASSWORD="synthetic",
        ASSET_FIELDS=json.dumps(
            {"4": ["General." + k for k in ("Model", "Purpose", "OS", "Firmware")]}
        ),
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    return state


async def test_bound_readonly_delta(backend):
    raw = json.dumps(manifest()).encode()
    report = await compare_manifest(raw, json.dumps(binding(raw)).encode())
    assert [r["status"] for r in report["fields"]] == [
        "conflict",
        "fill_candidate",
        "unknown",
        "not_provided",
    ]
    assert report["fields"][2]["current_value"] == "PRIVATE-os"
    assert report["ready_for_write"] is False
    public = public_summary(report)
    assert "PRIVATE" not in json.dumps(public) and "0002" not in json.dumps(public)
    assert public["counts"]["conflict"] == 1 and public["network_checked"]
    assert public["unprocessed_relation_count"] == 1
    assert len(backend["requests"]) == 6


@pytest.mark.parametrize("status", ["partial", "failed"])
async def test_incomplete_source_before_configuration_or_network(status):
    doc = manifest()
    doc["source"]["run_status"] = status
    raw = json.dumps(doc).encode()
    result = await compare_manifest(raw, json.dumps(binding(raw)).encode())
    assert result["status"] == "blocked_source" and not result["network_checked"]


@pytest.mark.parametrize(
    "mutate",
    [
        lambda b: b.update(manifest_sha256="0" * 64),
        lambda b: b["subject"].update(key="other"),
        lambda b: b.update(target_url="https://other.invalid/api/v1"),
        lambda b: b.update(asset_number="other"),
        lambda b: b.update(class_id=5),
        lambda b: b["fields"].update(model="General.Secret"),
        lambda b: b["fields"].update(purpose="General.Model"),
    ],
)
async def test_binding_drift_and_policy_fail_closed(backend, mutate):
    raw = json.dumps(manifest()).encode()
    b = binding(raw)
    mutate(b)
    with pytest.raises(IntakeError):
        await compare_manifest(raw, json.dumps(b).encode())


@pytest.mark.parametrize("status", [401, 403, 404, 500])
async def test_read_failures_never_empty_success(backend, status):
    backend["status"]["cmdb/configitems/2/versions/3"] = status
    raw = json.dumps(manifest()).encode()
    with pytest.raises(IntakeError):
        await compare_manifest(raw, json.dumps(binding(raw)).encode())
    assert backend["requests"][-1].method == "DELETE"


async def test_concurrent_version_change_aborts(backend):
    backend["drift"] = True
    raw = json.dumps(manifest()).encode()
    with pytest.raises(IntakeError):
        await compare_manifest(raw, json.dumps(binding(raw)).encode())


async def test_unchanged_attribute_is_same(backend):
    backend["version"]["Data"]["General"]["Model"] = "PRIVATE"
    raw = json.dumps(manifest()).encode()
    result = await compare_manifest(raw, json.dumps(binding(raw)).encode())
    assert result["fields"][0]["status"] == "same"


@pytest.mark.parametrize(
    "mode", ["definition_id", "fingerprint", "missing_version", "version_identity"]
)
async def test_schema_version_and_identity_mismatch_abort(backend, mode):
    if mode in ("definition_id", "fingerprint"):
        definition = copy.deepcopy(backend["definitions"][0])
        if mode == "definition_id":
            definition["DefinitionID"] = 20
        else:
            definition["Definition"][0]["Name"] = "changed"
        backend["definitions"] = [definition]
    elif mode == "missing_version":
        backend["asset"]["LastVersionID"] = None
    else:
        backend["version"]["ConfigItemID"] = 99
    raw = json.dumps(manifest()).encode()
    with pytest.raises(IntakeError):
        await compare_manifest(raw, json.dumps(binding(raw)).encode())


@pytest.mark.parametrize(
    "key,value",
    [
        ("KIX_PASSWORD", None),
        ("KIX_BASE_URL", "PRIVATE-invalid"),
        ("KIX_ASSET_FIELDS", "PRIVATE-invalid"),
    ],
)
async def test_bad_configuration_before_auth(backend, monkeypatch, key, value):
    if value is None:
        monkeypatch.delenv(key)
    else:
        monkeypatch.setenv(key, value)
    raw = json.dumps(manifest()).encode()
    with pytest.raises(IntakeError) as error:
        await compare_manifest(raw, json.dumps(binding(raw)).encode())
    assert not backend["requests"] and "PRIVATE" not in str(error.value)


@pytest.mark.parametrize("private_report", [False, True])
def test_compare_cli_partial_is_offline_and_private(private_report, tmp_path, capsys):
    doc = manifest()
    doc["source"]["run_status"] = "partial"
    raw = json.dumps(doc).encode()
    inputfile = tmp_path / "input.json"
    inputfile.write_bytes(raw)
    target = tmp_path / "binding.json"
    target.write_text(json.dumps(binding(raw)))
    reportfile = tmp_path / "private.json"
    args = ["compare", str(inputfile), "--binding", str(target)]
    if private_report:
        args.extend(["--report", str(reportfile)])
    assert main(args) == 0
    output = capsys.readouterr()
    assert json.loads(output.out)["status"] == "blocked_source" and "PRIVATE" not in output.out
    assert reportfile.exists() == private_report
    if private_report:
        assert stat.S_IMODE(reportfile.stat().st_mode) == 0o600
