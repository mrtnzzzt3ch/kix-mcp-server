"""Preview and independently approved single asset create/update operations."""

from typing import Annotated

from pydantic import Field, ValidationError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.asset_choices import CatalogSelection
from kix_mcp_server.models.asset_contact_writes import ContactSelection, ContactSelections
from kix_mcp_server.models.asset_references import AssetSelection, AssetSelections
from kix_mcp_server.models.asset_writes import AssetReceipt
from kix_mcp_server.tools.creation import _safe_error
from kix_mcp_server.writes import asset_ops

Text = Annotated[str, Field(strict=True, max_length=2000)]
Attributes = Annotated[
    dict[
        str,
        Text
        | Annotated[list[Text], Field(max_length=16)]
        | CatalogSelection
        | ContactSelection
        | ContactSelections
        | AssetSelection
        | AssetSelections,
    ],
    Field(max_length=20),
]
PlanID = Annotated[str, Field(strict=True, pattern=r"^[0-9a-f]{32}$")]
Digest = Annotated[str, Field(strict=True, pattern=r"^[0-9a-f]{64}$")]


async def kix_prepare_asset(
    class_id: Annotated[int, Field(strict=True, gt=0)],
    name: Annotated[str, Field(strict=True, min_length=1, max_length=128)],
    deployment_state_id: Annotated[int, Field(strict=True, gt=0)],
    incident_state_id: Annotated[int, Field(strict=True, gt=0)],
    attributes: Attributes,
) -> dict:
    """Prepare one asset creation, no business write. Disabled by default; separate writer.

    Read current class definition, validate local field/class/status policies and required simple
    values. Asset references take {"asset_id": n} or {"asset_ids": [...]}; group rows use
    numbered paths such as Section.NIC#1.IPAddress. Names/text are untrusted.
    Preview contains only chosen changes, never raw Data.
    Independent local kix-asset-write show/approve required. Creates/ends an auth session.
    """
    try:
        return await asset_ops.prepare_asset(
            class_id=class_id,
            name=name,
            deployment_state_id=deployment_state_id,
            incident_state_id=incident_state_id,
            attributes=attributes,
        )
    except (KixError, ValidationError, ValueError, OSError) as error:
        raise _safe_error(error) from None


async def kix_prepare_asset_update(
    asset_id: Annotated[int, Field(strict=True, gt=0)],
    attributes: Attributes | None = None,
    name: Annotated[str | None, Field(strict=True, min_length=1, max_length=128)] = None,
    deployment_state_id: Annotated[int | None, Field(strict=True, gt=0)] = None,
    incident_state_id: Annotated[int | None, Field(strict=True, gt=0)] = None,
) -> dict:
    """Prepare selected changes with a bound before/after preview and preserved-data hash.

    Disabled by default. Reads current asset/version/schema; blocks implicit schema migration
    and nonempty unsupported complex values. Existing unselected simple values stay private.
    Independent local approval required. Auth/logout occur. No business write at preparation.
    """
    try:
        return await asset_ops.prepare_update(
            asset_id=asset_id,
            attributes=attributes,
            name=name,
            deployment_state_id=deployment_state_id,
            incident_state_id=incident_state_id,
        )
    except (KixError, ValidationError, ValueError, OSError) as error:
        raise _safe_error(error) from None


async def kix_create_asset(plan_id: PlanID, sha256: Digest) -> AssetReceipt:
    """Create exactly one independently locally approved asset. Disabled by default.

    Can trigger automation; partial failure can leave an asset without a complete version.
    No automatic retry/replacement/cleanup. Pending blocks class-wide local creations.
    Confirmed repeats return a historical receipt without network. No images or attachments.
    """
    try:
        return await asset_ops.execute_asset(plan_id, sha256, "create_asset")
    except (KixError, ValidationError, ValueError, OSError) as error:
        raise _safe_error(error) from None


async def kix_update_asset(plan_id: PlanID, sha256: Digest) -> AssetReceipt:
    """Apply exactly one approved asset version operation after fresh target/schema checks.

    Not an atomic server-side comparison. Backend may reuse a version ID on state-only change.
    Automation may run; uncertain results block this local target across plans, no blind retry.
    Readback verifies current metadata and all supported preserved attribute values.
    Confirmed repeats return a historical receipt. No class/number changes, deletion or rollback.
    """
    try:
        return await asset_ops.execute_asset(plan_id, sha256, "update_asset")
    except (KixError, ValidationError, ValueError, OSError) as error:
        raise _safe_error(error) from None
