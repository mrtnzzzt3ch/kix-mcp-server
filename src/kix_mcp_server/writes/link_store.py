"""Private Link proposals and independent local operator approvals (F1)."""

import fcntl
import os
import time
from contextlib import contextmanager
from pathlib import Path

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.link_write_config import LinkWriteSettings, LinkWriteSwitch
from kix_mcp_server.local_files import read_private, reject_symlinks, secure_directory
from kix_mcp_server.models.asset_schema import fingerprint
from kix_mcp_server.models.link_writes import (
    ExistingLink,
    LinkPreview,
    LinkProposal,
    StoredLinkPlan,
)
from kix_mcp_server.models.write_plans import PlanApproval

DIRECTORY = Path(".kix-mcp-writes/links")
TTL_SECONDS = 900


def directory() -> Path:
    from kix_mcp_server.write_storage import link_directory

    return link_directory(DIRECTORY)


def settings(operation: str) -> LinkWriteSettings:
    from kix_mcp_server import workbench_config

    if workbench_config._active is not None:
        workbench_config.require_operation(operation)
    switch = LinkWriteSwitch()
    if not switch.enabled or not switch.links_enabled:
        raise KixError("Link writing is disabled locally.")
    return LinkWriteSettings()


def digest(proposal: LinkProposal) -> str:
    return fingerprint(proposal.model_dump(mode="json"))


def path_for(plan_id: str) -> Path:
    PlanApproval(plan_id=plan_id, sha256="0" * 64)
    return directory() / f"{plan_id}.json"


@contextmanager
def file_lock(key: str):
    secure_directory(directory())
    path = directory() / f"{key}.lock"
    reject_symlinks(path)
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "r+b") as stream:
        read_private(path)
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise KixError("Another local link operation holds this lock.") from None
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


@contextmanager
def locked_plan(plan_id: str):
    path = path_for(plan_id)
    with file_lock(plan_id):
        stored = StoredLinkPlan.model_validate_json(read_private(path))
        if stored.proposal.plan_id != plan_id:
            raise KixError("Stored link plan ID does not match.")
        yield path, stored


def pair_key(target_url: str, proposal: LinkProposal) -> str:
    ends = sorted(
        [
            [proposal.source.object_type, proposal.source.object_id],
            [proposal.target.object_type, proposal.target.object_id],
        ]
    )
    return "pair-" + fingerprint([target_url.rstrip("/"), ends])


@contextmanager
def pair_guard(target_url: str, proposal: LinkProposal):
    key = pair_key(target_url, proposal)
    with file_lock(key):
        pending = directory() / f"{key}.pending.json"
        if pending.exists() or pending.is_symlink():
            read_private(pending)
            raise KixError("Linked objects have an unresolved outcome; manual review required.")
        yield pending


def check(stored: StoredLinkPlan, sha256: str, config: LinkWriteSettings) -> None:
    p = stored.proposal
    from kix_mcp_server.write_storage import validate_plan_binding

    validate_plan_binding(p.local_binding, p.operation)
    if (
        digest(p) != sha256
        or p.target_url != str(config.base_url)
        or p.writer_login != config.username
    ):
        raise KixError("Link plan, target or writer binding changed.")
    config.require_type(p.source.object_type, p.target.object_type, p.link_type)
    if stored.status != "confirmed" and p.expires_at <= int(time.time()):
        raise KixError("Link plan expired; do not retry an uncertain write with another plan.")


def preview(stored: StoredLinkPlan) -> LinkPreview:
    return LinkPreview(
        **stored.proposal.model_dump(),
        sha256=digest(stored.proposal),
        state=stored.status,
        existing=stored.existing,
        existing_complete=stored.existing_complete,
    )


def persist(
    proposal: LinkProposal,
    existing: list[ExistingLink] | None = None,
    existing_complete: bool | None = None,
) -> LinkPreview:
    stored = StoredLinkPlan(
        proposal=proposal, existing=existing or [], existing_complete=existing_complete
    )
    secure_directory(directory())
    descriptor = os.open(
        path_for(proposal.plan_id), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(descriptor, "w") as output:
        output.write(stored.model_dump_json())
        output.flush()
        os.fsync(output.fileno())
    return preview(stored)


def inspect_link_plan(plan_id: str) -> LinkPreview:
    with locked_plan(plan_id) as (_, stored):
        return preview(stored)


def approve_link_plan(plan_id: str, sha256: str) -> LinkPreview:
    with locked_plan(plan_id) as (_, stored):
        from kix_mcp_server import workbench_config

        operation = stored.proposal.operation
        config = (
            workbench_config.policy_settings(operation)
            if workbench_config._active
            else settings(operation)
        )
        check(stored, sha256, config)
        if stored.status != "planned":
            raise KixError("Only an unused link plan can be approved.")
        approval = PlanApproval(plan_id=plan_id, sha256=sha256)
        path = directory() / f"{plan_id}.approval.json"
        reject_symlinks(path)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "w") as output:
            output.write(approval.model_dump_json())
            output.flush()
            os.fsync(output.fileno())
        return preview(stored)


def read_approval(plan_id: str, sha256: str) -> PlanApproval:
    approval = PlanApproval.model_validate_json(
        read_private(directory() / f"{plan_id}.approval.json")
    )
    if approval.plan_id != plan_id or approval.sha256 != sha256:
        raise KixError("Local operator approval does not match this link plan.")
    return approval
