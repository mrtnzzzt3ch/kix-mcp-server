"""Nonpersisting checks of incomplete asset drafts, never approval or write operations."""

from typing import Annotated

from pydantic import Field, ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_validation import AssetValidationReport
from kix_mcp_server.tools.asset_writes import Attributes
from kix_mcp_server.tools.creation import _safe_error
from kix_mcp_server.writes import asset_ops

ID = Annotated[int, Field(strict=True, gt=0)]
Name = Annotated[str, Field(strict=True, max_length=128)]


async def _validate(operation, **values):
    try:
        return await asset_ops.validate_asset_draft(operation, **values)
    except (KixError, ValidationError, ValueError, OSError) as error:
        raise _safe_error(error) from None


async def kix_validate_asset(
    class_id: ID | None = None,
    name: Name | None = None,
    deployment_state_id: ID | None = None,
    incident_state_id: ID | None = None,
    attributes: Attributes | None = None,
) -> AssetValidationReport:
    """Check an incomplete create draft and collect supported-field/required/policy findings.

    No plan persisted, no approval, no business write. Uses only separately opted-in writer
    credentials, never reader fallback. Disabled operation returns checked=false before auth.
    Values/defaults are never returned. Auth/logout occur for schema reads. ready_for_prepare
    is a past technical check, no reservation, rights proof or permission to write; Prepare and
    independent local review still required. Transport/auth/data errors abort, not partial success.
    """
    return await _validate(
        "create_asset",
        class_id=class_id,
        name=name,
        deployment_state_id=deployment_state_id,
        incident_state_id=incident_state_id,
        attributes=attributes,
    )


async def kix_validate_asset_update(
    asset_id: ID,
    attributes: Attributes | None = None,
    name: Name | None = None,
    deployment_state_id: ID | None = None,
    incident_state_id: ID | None = None,
) -> AssetValidationReport:
    """Check one update draft, report unchanged fields and aggregate schema/value/policy issues.

    Same separate writer opt-in, no persistence/approval/business write as create validation.
    Reads target/version/current schema, checks preservation limits; omitted values stay intact.
    No raw Data or unselected values returned. Auth/logout occur. Concurrent changes remain
    possible; readiness is historical and does not check/reserve local pending locks or approvals.
    Transport/auth/data failures abort. No automatic repair, schema migration or retry.
    """
    return await _validate(
        "update_asset",
        asset_id=asset_id,
        attributes=attributes,
        name=name,
        deployment_state_id=deployment_state_id,
        incident_state_id=incident_state_id,
    )
