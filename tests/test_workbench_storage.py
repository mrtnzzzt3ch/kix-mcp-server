"""Private desktop state must preserve legacy plans and share target guards."""

import json
from pathlib import Path

import pytest
from test_mcp_creation import creation as creation_fixture

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.workbench_config import activate, current_binding
from kix_mcp_server.write_storage import asset_directory, ticket_directory, validate_plan_binding

creation = creation_fixture


def policy(context="lab"):
    return dict(
        schema_version=1,
        context_id=context,
        base_url="https://writer.example.invalid/api/v1",
        writer_login="writer",
        operations=["create_ticket", "add_note", "set_state", "create_asset", "update_asset"],
        ticket=dict(
            note_channel_id=1,
            agent_sender_type_id=1,
            allowed_queue_ids=[1],
            allowed_state_ids=[2],
            allowed_priority_ids=[3],
            allowed_type_ids=[1],
            allowed_target_state_ids=[2, 3],
        ),
        asset=dict(
            fields={"4": ["General.Vendor"]}, deployment_state_ids=[16], incident_state_ids=[1]
        ),
    )


def configured(tmp_path, monkeypatch, *, context="lab", data=None, password="synthetic-secret"):
    root = tmp_path / "workspace"
    monkeypatch.setattr("kix_mcp_server.workbench_config.default_root", lambda: root)
    profile = tmp_path / (context + ".json")
    profile.write_text(json.dumps(data or policy(context)))
    profile.chmod(0o600)
    activate(context, profile, password)
    return root, profile


def test_default_paths_and_unbound_legacy():
    assert ticket_directory() == Path(".kix-mcp-writes")
    assert asset_directory() == Path(".kix-mcp-writes/assets")
    assert current_binding("create_ticket") is None
    validate_plan_binding(None, "create_ticket")


def test_bound_storage_and_policy_changes_fail_closed(tmp_path, monkeypatch):
    root, profile = configured(tmp_path, monkeypatch)
    binding = current_binding("create_ticket")
    assert ticket_directory() == root / "writes"
    assert asset_directory() == root / "writes/assets"
    validate_plan_binding(binding, "create_ticket")
    with pytest.raises(KixError, match="binding"):
        validate_plan_binding(None, "create_ticket")
    changed = policy()
    changed["ticket"]["allowed_state_ids"] = [2, 4]
    profile.write_text(json.dumps(changed))
    with pytest.raises(KixError, match="binding"):
        validate_plan_binding(binding, "create_ticket")


def test_foreign_context_and_missing_workspace_block(tmp_path, monkeypatch):
    root, _ = configured(tmp_path, monkeypatch)
    binding = current_binding("create_asset")
    with pytest.raises(KixError, match="binding"):
        validate_plan_binding(binding.model_copy(update={"context_id": "other"}), "create_asset")
    (root / "workspace.json").unlink()
    with pytest.raises(KixError):
        current_binding("create_asset")


def test_shared_target_guard_survives_context_restart(tmp_path, monkeypatch):
    from kix_mcp_server import workbench_config as config
    from kix_mcp_server.local_files import save_journal
    from kix_mcp_server.models.write_plans import PlanApproval
    from kix_mcp_server.writes.state_guard import locked_target

    configured(tmp_path, monkeypatch)
    with locked_target("https://writer.example.invalid/api/v1", 1) as marker:
        save_journal(marker, PlanApproval(plan_id="a" * 32, sha256="b" * 64))
    monkeypatch.setattr(config, "_active", None)
    configured(tmp_path, monkeypatch, context="other")
    with pytest.raises(KixError, match="unresolved"):
        with locked_target("https://writer.example.invalid/api/v1", 1):
            pytest.fail("must retain target pending")


async def test_bound_ticket_approval_without_password_and_execution(
    creation, tmp_path, monkeypatch
):
    from test_mcp_creation import ARGS

    from kix_mcp_server import workbench_config as config
    from kix_mcp_server.writes import service

    root, _ = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    assert preview.local_binding == current_binding("create_ticket")
    config._active.password = None
    service.approve_plan(preview.plan_id, preview.sha256)
    assert creation["requests"] == []
    from pydantic import SecretStr

    config._active.password = SecretStr("synthetic-secret")
    result = await service.create_ticket(preview.plan_id, preview.sha256)
    assert result.ticket_id == 7
    assert (await service.create_ticket(preview.plan_id, preview.sha256)).replayed
    assert (root / "writes" / (preview.plan_id + ".json")).exists()


async def test_profile_mutation_during_auth_prevents_business_request(
    creation, tmp_path, monkeypatch
):
    import httpx
    from test_mcp_creation import ARGS

    from kix_mcp_server.api.creation import TicketCreateClient
    from kix_mcp_server.writes import service

    _, path = configured(tmp_path, monkeypatch)
    preview = service.prepare_ticket(**ARGS)
    service.approve_plan(preview.plan_id, preview.sha256)
    seen = []

    def handle(r):
        seen.append((r.method, r.url.path))
        if r.url.path.endswith("/auth"):
            changed = policy()
            changed["ticket"]["allowed_state_ids"] = [2, 4]
            path.write_text(json.dumps(changed))
            return httpx.Response(201, json={"Token": "synthetic"})
        assert r.method == "DELETE"
        return httpx.Response(204)

    monkeypatch.setattr(
        service,
        "TicketCreateClient",
        lambda settings: TicketCreateClient(settings, transport=httpx.MockTransport(handle)),
    )
    with pytest.raises(KixError, match="binding"):
        await service.create_ticket(preview.plan_id, preview.sha256)
    assert len(seen) == 2


def test_bound_desktop_plan_cannot_execute_in_legacy_mode():
    from kix_mcp_server.models.local_binding import LocalPlanBinding

    binding = LocalPlanBinding(workspace_id="a" * 32, context_id="lab", profile_sha256="b" * 64)
    with pytest.raises(KixError, match="binding"):
        validate_plan_binding(binding, "create_ticket")


@pytest.mark.parametrize("asset", [False, True])
def test_two_processes_share_workbench_target_lock(tmp_path, monkeypatch, asset):
    import subprocess
    import sys

    from kix_mcp_server.writes.state_guard import locked_target

    root, _ = configured(tmp_path, monkeypatch)
    script = """
import sys
from pathlib import Path
from kix_mcp_server.workbench_config import activate
from kix_mcp_server.writes.state_guard import locked_target
from kix_mcp_server.api.errors import KixError
activate("other", root=Path(sys.argv[1]))
from kix_mcp_server.writes.asset_store import target_guard
lock = (target_guard("https://writer.example.invalid/api/v1", "create_asset", 4)
        if sys.argv[2] == "asset" else locked_target("https://writer.example.invalid/api/v1", 1))
try:
    with lock:
        raise SystemExit("lock incorrectly acquired")
except KixError:
    print("locked")
"""
    from kix_mcp_server.writes.asset_store import target_guard

    lock = (
        target_guard("https://writer.example.invalid/api/v1", "create_asset", 4)
        if asset
        else locked_target("https://writer.example.invalid/api/v1", 1)
    )
    with lock:
        result = subprocess.run(
            [sys.executable, "-c", script, str(root), "asset" if asset else "state"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    assert result.returncode == 0 and result.stdout.strip() == "locked"
