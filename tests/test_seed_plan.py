"""Offline synthetic plans; never contacts KIX or reads MCP credentials."""

import json

import pytest
from pydantic import ValidationError

from kix_mcp_server.seed.config import SeedSettings
from kix_mcp_server.seed.plan import build_plan, plan_digest

ARGS = dict(
    run_id="pilot",
    target_url="https://kix.example.invalid/api/v1",
    writer_login="example-writer",
    queue_id=1,
    state_id=2,
    priority_id=3,
    type_id=1,
    channel_id=3,
    sender_type_id=1,
)


def test_plan_is_deterministic_and_roundtrips():
    plan = build_plan(**ARGS)
    assert len(plan.items) == 3
    assert plan.items[0].expected_title == "[MCP-SEED:pilot:0001] Synthetic ticket"
    assert plan_digest(plan) == plan_digest(build_plan(**ARGS))
    assert plan_digest(type(plan).model_validate_json(plan.model_dump_json())) == plan_digest(plan)
    article = plan.items[0].ticket.articles[0]
    assert article.customer_visible == 0 and article.do_not_send_email == 1
    assert article.no_agent_notify == 1
    assert article.content_type == "text/plain; charset=utf-8"
    assert "password" not in plan.model_dump_json().lower()


@pytest.mark.parametrize(
    "changes",
    [
        dict(count=0),
        dict(count=21),
        dict(count=True),
        dict(queue_id=True),
        dict(sender_type_id=0),
        dict(run_id="../escape"),
        dict(run_id="x" * 33),
        dict(target_url="http://example.invalid/api/v1"),
        dict(target_url="https://user:secret@example.invalid/api/v1"),
        dict(target_url="https://example.invalid/api/v1?x=1"),
        dict(writer_login=" reader "),
    ],
)
def test_invalid_plans_fail_before_network(changes):
    with pytest.raises((ValidationError, ValueError)):
        build_plan(**(ARGS | changes))


def test_every_synthetic_change_changes_digest():
    baseline = plan_digest(build_plan(**ARGS))
    for changes in [
        dict(run_id="other"),
        dict(writer_login="other"),
        dict(queue_id=4),
        dict(target_url="https://other.example.invalid/api/v1"),
        dict(count=4),
    ]:
        assert plan_digest(build_plan(**(ARGS | changes))) != baseline


def test_plan_rejects_tampering_and_unknown_fields():
    from kix_mcp_server.models.seed import SeedPlan

    data = json.loads(build_plan(**ARGS).model_dump_json())
    data["items"][0]["ticket"]["title"] = "real customer"
    with pytest.raises(ValidationError):
        SeedPlan.model_validate_json(json.dumps(data))
    data = json.loads(build_plan(**ARGS).model_dump_json())
    data["items"][0]["ticket"]["articles"][0]["to"] = "real@example.invalid"
    with pytest.raises(ValidationError):
        SeedPlan.model_validate_json(json.dumps(data))


def test_seed_settings_never_fall_back_to_reader(monkeypatch, tmp_path):
    monkeypatch.setenv("KIX_USERNAME", "reader")
    (tmp_path / ".env").write_text("KIX_PASSWORD=reader-secret\n")
    with pytest.raises(ValidationError):
        SeedSettings()
    settings = SeedSettings(
        _env_file=None,
        base_url=ARGS["target_url"],
        username="example-writer",
        password="synthetic-password",
    )
    assert "synthetic-password" not in repr(settings)
    assert "synthetic-password" not in settings.model_dump_json()
