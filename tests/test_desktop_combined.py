"""A single desktop process retains separate reader/writer credential sources."""

import json

import pytest
from fastmcp import Client
from test_dialog_config import values
from test_internal_notes import notes as notes_fixture

from kix_mcp_server.config import KixSettings
from kix_mcp_server.writes.config import WriteSettings

notes = notes_fixture


def host(monkeypatch, tmp_path, **updates):
    monkeypatch.setattr(
        "kix_mcp_server.workbench_config.default_root", lambda: tmp_path / "workbench"
    )
    fields = values(CONTEXT="desktop", USERNAME="reader", PASSWORD="synthetic-reader", **updates)
    for key, value in fields.items():
        monkeypatch.setenv("KIX_PACKAGE_" + key, value)
    return fields


async def test_one_server_discovery_separate_sources_and_private_managed_policy(
    monkeypatch, tmp_path
):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path)
    server = bootstrap()
    assert KixSettings().username == "reader"
    assert KixSettings().password.get_secret_value() == "synthetic-reader"
    assert WriteSettings().username == "writer"
    assert WriteSettings().password.get_secret_value() == "synthetic-writer"
    async with Client(server) as client:
        names = {t.name for t in await client.list_tools()}
        assert len(names) == 43 and not any("approve" in n for n in names)
        info = (await client.call_tool("kix_writer_info", {})).structured_content
        assert info["configuration_source"] == "package_dialog"
        assert info["enabled_operations"] == ["add_note"]
        assert not info["configuration_errors"]
        local = (await client.call_tool("server_info", {})).structured_content
        assert local["context"]["mode"] == "combined"
        assert local["context"]["business_writes"] == "independent_local_approval_required"
    text = (tmp_path / "workbench/dialog-profiles/lab.json").read_text()
    assert "synthetic-writer" not in text and "synthetic-reader" not in text
    helper = (tmp_path / "workbench/launcher/lab/KIX Freigabe.command").read_text()
    assert "--dialog-profile" in helper


async def test_invalid_writer_keeps_reader_and_disables_writes(monkeypatch, tmp_path):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, QUEUE_IDS="not-an-id")
    async with Client(bootstrap()) as client:
        info = (await client.call_tool("kix_writer_info", {})).structured_content
        assert info["enabled_operations"] == [] and "add_note" in info["configuration_errors"]
        result = await client.call_tool(
            "kix_prepare_ticket_note",
            dict(ticket_id=1, subject="test", body="test"),
            raise_on_error=False,
        )
        assert result.is_error
    assert KixSettings().username == "reader"
    assert not (tmp_path / "workbench").exists()


async def test_defaults_are_read_only_without_writer_files(monkeypatch, tmp_path):
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, WRITE_ENABLED="false")
    async with Client(bootstrap()) as client:
        info = (await client.call_tool("server_info", {})).structured_content
        assert info["context"]["business_writes"] == "blocked"
        writer = (await client.call_tool("kix_writer_info", {})).structured_content
        assert writer["helper_path"] is None and writer["enabled_operations"] == []
    assert not (tmp_path / "workbench").exists()


async def test_snapshot_change_blocks_writer_but_not_reader(monkeypatch, tmp_path):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path)
    bootstrap()
    profile = tmp_path / "workbench/dialog-profiles/lab.json"
    data = json.loads(profile.read_text())
    data["ticket"]["allowed_queue_ids"] = [99]
    profile.write_text(json.dumps(data))
    with pytest.raises(KixError, match="dialog"):
        WriteSettings()
    assert KixSettings().username == "reader"


@pytest.mark.parametrize(
    "case", ["invalid_context", "bad_workspace", "foreign_snapshot", "expert_snapshot"]
)
async def test_redacted_setup_failures(monkeypatch, tmp_path, case, capsys):
    from test_workbench_storage import policy

    from kix_mcp_server.desktop_combined import bootstrap, main

    fields = host(monkeypatch, tmp_path)
    if case == "invalid_context":
        monkeypatch.setenv("KIX_PACKAGE_CONTEXT", "PRIVATE invalid")
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 2 and "PRIVATE" not in capsys.readouterr().err
        return
    if case == "bad_workspace":
        root = tmp_path / "workbench"
        root.mkdir(mode=0o700)
        (root / "unknown").write_text("keep")
    else:
        folder = tmp_path / "workbench/dialog-profiles"
        folder.mkdir(parents=True, mode=0o700)
        # Missing workspace identity in a nonempty root must remain blocked.
        if case == "foreign_snapshot":
            (folder / "lab.json").write_text(json.dumps(policy("foreign")))
        else:
            monkeypatch.setenv("KIX_PACKAGE_PROFILE", str(folder / "lab.json"))
    async with Client(bootstrap()) as client:
        info = (await client.call_tool("kix_writer_info", {})).structured_content
        assert not info["enabled_operations"] and info["configuration_errors"]
    assert KixSettings().username == fields["USERNAME"]


async def test_helper_is_review_only_and_profile_drift_during_preflight_blocks(
    notes, tmp_path, monkeypatch
):
    from test_internal_notes import ARGS
    from test_workbench_review import tty

    from kix_mcp_server.api.creation import TicketCreateClient
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.desktop_combined import bootstrap
    from kix_mcp_server.workbench_review import run_review
    from kix_mcp_server.writes import notes as note_ops
    from kix_mcp_server.writes import service

    host(monkeypatch, tmp_path)
    bootstrap()
    p = await note_ops.prepare_note(**ARGS)
    tty(monkeypatch, ["1"])
    assert run_review([]) == 2
    tty(monkeypatch, ["2", "ticket", p.plan_id, "ja"])
    assert run_review([]) == 0
    original = TicketCreateClient.get_ticket

    async def changed(self, ticket_id):
        result = await original(self, ticket_id)
        assert (
            json.loads((service.directory() / f"{p.plan_id}.json").read_text())["status"]
            == "planned"
        )
        profile = tmp_path / "workbench/dialog-profiles/lab.json"
        data = json.loads(profile.read_text())
        data["ticket"]["allowed_queue_ids"] = [99]
        profile.write_text(json.dumps(data))
        return result

    monkeypatch.setattr(TicketCreateClient, "get_ticket", changed)
    with pytest.raises(KixError, match="dialog"):
        await note_ops.add_note(p.plan_id, p.sha256)
    assert notes["article"] is None


async def test_combined_mock_note_flow_and_legacy_journal_compatibility(
    notes, tmp_path, monkeypatch
):
    import hashlib

    from test_internal_notes import ARGS
    from test_workbench_review import tty
    from test_workbench_storage import policy

    from kix_mcp_server.desktop_combined import bootstrap
    from kix_mcp_server.workbench_config import current_binding
    from kix_mcp_server.workbench_review import run_review

    old = policy()
    old["operations"] = ["add_note"]
    root = tmp_path / "workbench"
    root.mkdir(mode=0o700)
    (root / "workspace.json").write_text(json.dumps({"workspace_id": "a" * 32}))
    (root / "workspace.json").chmod(0o600)
    folder = root / "profiles"
    folder.mkdir(mode=0o700)
    original = folder / "lab.json"
    original.write_text(json.dumps(old))
    original.chmod(0o600)
    before = original.read_bytes()
    from kix_mcp_server.dialog_config import POLICY_KEYS

    host(monkeypatch, tmp_path, PROFILE=str(original), **{key: "" for key in POLICY_KEYS})
    async with Client(bootstrap()) as client:
        p = (await client.call_tool("kix_prepare_ticket_note", ARGS)).structured_content
        args = {k: p[k] for k in ("plan_id", "sha256")}
        assert (await client.call_tool("kix_add_ticket_note", args, raise_on_error=False)).is_error
        tty(monkeypatch, ["2", "ticket", p["plan_id"], "ja"])
        assert run_review([]) == 0
        receipt = (await client.call_tool("kix_add_ticket_note", args)).structured_content
        assert receipt["article_id"] == 9 and receipt["replayed"] is False
    from kix_mcp_server.models.workbench import WorkbenchProfile

    canonical = json.dumps(
        WorkbenchProfile.model_validate_json(json.dumps(old)).model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    )
    assert (
        current_binding("add_note").profile_sha256 == hashlib.sha256(canonical.encode()).hexdigest()
    )
    assert original.read_bytes() == before
    auth = [json.loads(r.content) for r in notes["requests"] if r.url.path.endswith("/auth")]
    assert auth and all(
        "synthetic-writer" in json.dumps(payload) and "synthetic-reader" not in json.dumps(payload)
        for payload in auth
    )


def test_main_runs_combined_without_banner(monkeypatch, tmp_path):
    from fastmcp import FastMCP

    from kix_mcp_server.desktop_combined import main

    host(monkeypatch, tmp_path, WRITE_ENABLED="false")
    seen = []
    monkeypatch.setattr(FastMCP, "run", lambda self, **kw: seen.append(kw))
    main()
    assert seen == [dict(transport="stdio", show_banner=False)]


def workspace(root):
    root.mkdir(mode=0o700, exist_ok=True)
    path = root / "workspace.json"
    path.write_text(json.dumps({"workspace_id": "a" * 32}))
    path.chmod(0o600)


@pytest.mark.parametrize(
    "case",
    ["foreign", "same_source", "changed_during_start", "changed_after_start", "existing_snapshot"],
)
async def test_managed_policy_sources_and_update_boundaries(monkeypatch, tmp_path, case):
    from test_workbench_storage import policy

    from kix_mcp_server import workbench_config as config
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.desktop_combined import bootstrap
    from kix_mcp_server.dialog_config import POLICY_KEYS
    from kix_mcp_server.models.workbench import WorkbenchProfile

    root = tmp_path / "workbench"
    workspace(root)
    folder = root / "dialog-profiles"
    folder.mkdir(mode=0o700)
    target = folder / "lab.json"
    data = policy("other" if case == "foreign" else "lab")
    target.write_text(json.dumps(data))
    target.chmod(0o600)
    keep = root / "writes"
    keep.mkdir(mode=0o700)
    (keep / "keep-pending").write_text("synthetic pending marker")
    if case in ("foreign", "existing_snapshot"):
        host(monkeypatch, tmp_path)
    else:
        source = target if case == "same_source" else tmp_path / "expert.json"
        source.write_text(json.dumps(data))
        source.chmod(0o600)
        host(monkeypatch, tmp_path, PROFILE=str(source), **{k: "" for k in POLICY_KEYS})
        if case == "changed_during_start":
            mutated = data | {"writer_login": "other"}
            monkeypatch.setattr(
                config,
                "load_profile",
                lambda p: WorkbenchProfile.model_validate_json(json.dumps(mutated)),
            )
    async with Client(bootstrap()) as client:
        info = (await client.call_tool("kix_writer_info", {})).structured_content
    if case in ("foreign", "same_source", "changed_during_start"):
        assert info["enabled_operations"] == [] and info["configuration_errors"]
    else:
        assert info["enabled_operations"] == ["add_note"]
        assert WriteSettings().username == "writer"
        if case == "changed_after_start":
            data["ticket"]["allowed_queue_ids"] = [99]
            source.write_text(json.dumps(data))
            with pytest.raises(KixError, match="Selected dialog profile"):
                WriteSettings()
    assert (keep / "keep-pending").read_text() == "synthetic pending marker"


async def test_reader_session_never_uses_writer_or_ambient_credentials(monkeypatch, tmp_path):
    import httpx

    from kix_mcp_server.api.connection import PROBES, ConnectionClient
    from kix_mcp_server.desktop_combined import bootstrap

    seen = []
    roots = {path: root for _, path, root, _ in PROBES}

    def handler(request):
        seen.append(request)
        if request.url.path.endswith("/auth"):
            payload = json.loads(request.content)
            assert "synthetic-reader" in json.dumps(payload)
            assert "synthetic-writer" not in json.dumps(payload)
            return httpx.Response(201, json={"Token": "reader-only"})
        if request.method == "DELETE":
            return httpx.Response(204)
        path = request.url.path.removeprefix("/api/v1/")
        return httpx.Response(200, json={roots[path]: []})

    monkeypatch.setattr(
        "kix_mcp_server.tools.connection.ConnectionClient",
        lambda settings: ConnectionClient(settings, transport=httpx.MockTransport(handler)),
    )
    host(monkeypatch, tmp_path)
    monkeypatch.setenv("KIX_PASSWORD", "wrong-ambient")
    monkeypatch.setenv("KIX_WRITE_PASSWORD", "wrong-writer-ambient")
    async with Client(bootstrap()) as client:
        assert (await client.call_tool("kix_check_connection", {})).structured_content[
            "status"
        ] == "ok"
    assert len(seen) == 7


async def test_existing_bound_approved_plan_survives_package_update(notes, tmp_path, monkeypatch):
    from test_internal_notes import ARGS
    from test_workbench_storage import policy

    from kix_mcp_server import context
    from kix_mcp_server import workbench_config as config
    from kix_mcp_server.desktop_combined import bootstrap
    from kix_mcp_server.dialog_config import POLICY_KEYS
    from kix_mcp_server.writes import notes as note_ops
    from kix_mcp_server.writes import service

    root = tmp_path / "workbench"
    source = tmp_path / "legacy.json"
    data = policy()
    data["operations"] = ["add_note"]
    source.write_text(json.dumps(data))
    source.chmod(0o600)
    config.activate("lab", source, "synthetic-writer", root=root)
    p = await note_ops.prepare_note(**ARGS)
    service.approve_plan(p.plan_id, p.sha256)
    workspace_bytes = (root / "workspace.json").read_bytes()
    monkeypatch.setattr(config, "_active", None)
    monkeypatch.setattr(context, "_desktop_context", None)
    context.get_context.cache_clear()
    host(monkeypatch, tmp_path, PROFILE=str(source), **{k: "" for k in POLICY_KEYS})
    async with Client(bootstrap()) as client:
        assert service.inspect_plan(p.plan_id).sha256 == p.sha256
        receipt = (
            await client.call_tool(
                "kix_add_ticket_note", {"plan_id": p.plan_id, "sha256": p.sha256}
            )
        ).structured_content
        assert receipt["article_id"] == 9
    assert (root / "workspace.json").read_bytes() == workspace_bytes
    assert json.loads(source.read_text()) == data


async def test_discovery_policy_from_dialog_is_separate_from_writer(monkeypatch, tmp_path):
    from kix_mcp_server.asset_config import AssetDiscoveryPolicy, AssetPolicy
    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, ASSET_DISCOVERY_ENABLED="true", ASSET_SCHEMA_CLASS_IDS="[4]")
    bootstrap()
    assert AssetDiscoveryPolicy().discovery_enabled
    assert AssetDiscoveryPolicy().schema_class_ids == (4,)
    assert not AssetPolicy().fields
    assert "KIX_PACKAGE_ASSET_DISCOVERY_ENABLED" not in __import__("os").environ


async def test_identity_profiles_and_reader_values_are_separate_from_writer(monkeypatch, tmp_path):
    from kix_mcp_server.asset_config import AssetIdentityPolicy, AssetPolicy
    from kix_mcp_server.desktop_combined import bootstrap

    host(
        monkeypatch,
        tmp_path,
        ASSET_IDENTITY_FIELDS='{"4":["Serial"]}',
        ASSET_READER_FIELDS='{"4":["Serial"]}',
    )
    bootstrap()
    assert AssetIdentityPolicy().paths(4) == ("Serial",)
    assert AssetPolicy().paths(4) == ("Serial",)


async def test_catalog_reader_and_writer_policies_are_distinct(monkeypatch, tmp_path):
    from kix_mcp_server.asset_config import AssetChoicePolicy, AssetWriteSettings
    from kix_mcp_server.desktop_combined import bootstrap

    host(
        monkeypatch,
        tmp_path,
        CREATE_ASSET="true",
        ASSET_FIELDS="4:Vendor",
        DEPLOYMENT_STATE_IDS="16",
        INCIDENT_STATE_IDS="1",
        ASSET_READER_CHOICES='{"4":{"Vendor":"Synthetic::Vendor"}}',
        ASSET_CHOICE_FIELDS='{"4":{"Vendor":{"catalog_class":"Synthetic::Vendor","item_ids":[22]}}}',
    )
    bootstrap()
    assert AssetChoicePolicy().catalog(4, "Vendor") == "Synthetic::Vendor"
    assert AssetWriteSettings().asset_choice_fields["4"]["Vendor"].item_ids == [22]


@pytest.mark.parametrize("blank", ["", "  \t"])
async def test_cleared_optional_reader_json_fields_use_disabled_defaults(
    monkeypatch, tmp_path, blank
):
    from kix_mcp_server.asset_config import (
        AssetChoicePolicy,
        AssetDiscoveryPolicy,
        AssetIdentityPolicy,
        AssetPolicy,
    )
    from kix_mcp_server.desktop_combined import bootstrap

    host(
        monkeypatch,
        tmp_path,
        ASSET_SCHEMA_CLASS_IDS=blank,
        ASSET_IDENTITY_FIELDS=blank,
        ASSET_READER_FIELDS=blank,
        ASSET_READER_CHOICES=blank,
    )
    bootstrap()
    assert AssetDiscoveryPolicy().schema_class_ids == ()
    assert AssetIdentityPolicy().identity_fields == {}
    assert AssetPolicy().fields == {}
    assert AssetChoicePolicy().choice_fields == {}
    assert KixSettings().password.get_secret_value() == "synthetic-reader"


@pytest.mark.parametrize("raw", ["4", "{private-invalid-json"])
async def test_reader_schema_configuration_error_is_redacted_without_write_advice(
    monkeypatch, tmp_path, raw
):
    from fastmcp.exceptions import ToolError

    from kix_mcp_server.desktop_combined import bootstrap

    host(monkeypatch, tmp_path, ASSET_SCHEMA_CLASS_IDS=raw)
    async with Client(bootstrap()) as client:
        assert "kix_get_asset_schema" in {t.name for t in await client.list_tools()}
        with pytest.raises(ToolError, match="local reader configuration") as caught:
            await client.call_tool("kix_get_asset_schema", {"class_id": 4})
    assert "private-invalid-json" not in str(caught.value)
    assert "write configuration" not in str(caught.value)
