"""Deterministic offline planning; no credentials or HTTP imports."""

import hashlib
import json

from pydantic import TypeAdapter

from kix_mcp_server.models.seed import SeedArticle, SeedItem, SeedPlan, SeedTicket


def build_plan(
    *,
    run_id: str,
    target_url: str,
    writer_login: str,
    count: int = 3,
    queue_id: int,
    state_id: int,
    priority_id: int,
    type_id: int,
    channel_id: int,
    sender_type_id: int,
) -> SeedPlan:
    count = TypeAdapter(int).validate_python(count, strict=True)
    if not 1 <= count <= 20:
        raise ValueError("Expected 1..20 synthetic tickets")
    items = []
    for ordinal in range(1, count + 1):
        title = f"[MCP-SEED:{run_id}:{ordinal:04d}] Synthetic ticket"
        article = SeedArticle(
            subject=title,
            body=f"Synthetic test data only. {title}",
            content_type="text/plain; charset=utf-8",
            channel_id=channel_id,
            sender_type_id=sender_type_id,
            customer_visible=0,
            do_not_send_email=1,
            no_agent_notify=1,
        )
        items.append(
            SeedItem(
                ordinal=ordinal,
                expected_title=title,
                ticket=SeedTicket(
                    title=title,
                    queue_id=queue_id,
                    state_id=state_id,
                    priority_id=priority_id,
                    type_id=type_id,
                    articles=(article,),
                ),
            )
        )
    return SeedPlan(
        run_id=run_id, target_url=target_url, writer_login=writer_login, items=tuple(items)
    )


def plan_digest(plan: SeedPlan) -> str:
    canonical = json.dumps(plan.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
