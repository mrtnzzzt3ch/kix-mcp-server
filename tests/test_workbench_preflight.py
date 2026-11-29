"""Policy changes during each existing network preflight must prevent business requests."""

import json

import pytest
from test_asset_details import FIELDS
from test_asset_writes import CREATE, UPDATE
from test_asset_writes import asset_write as asset_fixture
from test_internal_notes import ARGS as NOTE_ARGS
from test_internal_notes import notes as notes_fixture
from test_ticket_states import ARGS as STATE_ARGS
from test_ticket_states import states as states_fixture
from test_workbench_storage import configured, policy

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.writes import asset_ops, service
from kix_mcp_server.writes import notes as note_ops
from kix_mcp_server.writes import states as state_ops

asset_write = asset_fixture
notes = notes_fixture
states = states_fixture


def mutate(path):
    changed = json.loads(path.read_text())
    changed["ticket"]["allowed_state_ids"] = [2, 4]
    path.write_text(json.dumps(changed))


async def test_note_policy_drift_after_target_read(notes, tmp_path, monkeypatch):
    from kix_mcp_server.api.creation import TicketCreateClient

    _, path = configured(tmp_path, monkeypatch)
    preview = await note_ops.prepare_note(**NOTE_ARGS)
    service.approve_plan(preview.plan_id, preview.sha256)
    before = TicketCreateClient.get_ticket

    async def changed(self, ticket_id):
        result = await before(self, ticket_id)
        mutate(path)
        return result

    monkeypatch.setattr(TicketCreateClient, "get_ticket", changed)
    with pytest.raises(KixError, match="binding"):
        await note_ops.add_note(preview.plan_id, preview.sha256)
    assert notes["article"] is None


async def test_status_policy_drift_after_target_read(states, tmp_path, monkeypatch):
    p = policy()
    p["ticket"]["allowed_target_state_ids"] = [4]
    _, path = configured(tmp_path, monkeypatch, data=p)
    preview = await state_ops.prepare_state(**STATE_ARGS)
    service.approve_plan(preview.plan_id, preview.sha256)
    states["on_read"] = lambda: mutate(path)
    with pytest.raises(KixError, match="binding"):
        await state_ops.set_state(preview.plan_id, preview.sha256)
    assert not states["patched"]


@pytest.mark.parametrize("operation", ["create_asset", "update_asset"])
async def test_asset_policy_drift_after_schema_read(asset_write, tmp_path, monkeypatch, operation):
    from kix_mcp_server.writes.asset_store import approve_asset_plan

    p = policy()
    p["asset"]["fields"] = {"4": FIELDS}
    _, path = configured(tmp_path, monkeypatch, data=p)
    preview = await (
        asset_ops.prepare_asset(**CREATE)
        if operation == "create_asset"
        else asset_ops.prepare_update(**UPDATE)
    )
    approve_asset_plan(preview["plan_id"], preview["sha256"])
    asset_write["on_schema"] = lambda: mutate(path)
    with pytest.raises(KixError, match="binding"):
        await asset_ops.execute_asset(preview["plan_id"], preview["sha256"], operation)
    assert asset_write["post_count"] == 0
