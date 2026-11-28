"""Fixed organisation GETs, preserving per-object visibility and bounded fan-out."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.contacts import ContactClient, positive_id
from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.contacts import ContactPageRequest, ContactSummary, OrganisationSummary
from kix_mcp_server.models.organisations import (
    ContactOrganisations,
    MembershipPageRequest,
    OrganisationPage,
    OrganisationResolution,
    OrganisationSearch,
)

ORG_FIELDS = "Organisation.ID,Organisation.Name,Organisation.Number"
MEMBERSHIP_KEYS = ("ID", "PrimaryOrganisationID", "OrganisationIDs")


class OrganisationClient(ContactClient):
    async def list_organisations(self, *, limit=10, offset=0) -> OrganisationPage:
        try:
            page = ContactPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError("Expected limit 1..100 and non-negative integer offset.") from None
        return await self._organisation_page(page)

    async def search_organisations(self, search: OrganisationSearch) -> OrganisationPage:
        return await self._organisation_page(search)

    async def _organisation_page(self, page) -> OrganisationPage:
        params = dict(
            limit=page.limit, offset=page.offset, fields=ORG_FIELDS, sort="Organisation.ID:numeric"
        )
        if isinstance(page, OrganisationSearch):
            params["search"] = json.dumps(page.to_search(), separators=(",", ":"))
        data = await request_json(
            self._http, "GET", "organisations", headers=self._headers(), params=params
        )
        try:
            raw = data["Organisation"]
            if not isinstance(raw, list) or len(raw) > page.limit:
                raise ValueError("Invalid organisation page")
            organisations = [OrganisationSummary.model_validate(item) for item in raw]
            ids = [o.organisation_id for o in organisations]
            if ids != sorted(set(ids)):
                raise ValueError("Duplicate or unsorted organisation IDs")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid organisation page.") from None
        return OrganisationPage(
            organisations=organisations,
            count=len(organisations),
            limit=page.limit,
            offset=page.offset,
        )

    async def get_organisation(self, organisation_id: int) -> OrganisationSummary:
        positive_id(organisation_id)
        return await self._get_organisation(organisation_id)

    async def _resolve_organisation(self, organisation_id: int) -> OrganisationResolution:
        try:
            organisation = await self.get_organisation(organisation_id)
        except KixError as error:
            if not isinstance(error, KixHTTPError) or error.status_code not in (403, 404):
                raise
            return OrganisationResolution(organisation_id=organisation_id, status="unavailable")
        return OrganisationResolution(
            organisation_id=organisation_id, status="resolved", organisation=organisation
        )

    async def get_contact_organisations(
        self, contact_id: int, *, limit=10, offset=0
    ) -> ContactOrganisations:
        positive_id(contact_id)
        try:
            page = MembershipPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError(
                "Expected membership limit 1..20 and non-negative integer offset."
            ) from None
        data = await request_json(
            self._http,
            "GET",
            f"contacts/{contact_id}",
            headers=self._headers(),
            params={"fields": ",".join("Contact." + key for key in MEMBERSHIP_KEYS)},
        )
        try:
            raw = data["Contact"]
            if not isinstance(raw, dict):
                raise ValueError("Expected contact object")
            contact = ContactSummary.model_validate(
                {k: raw[k] for k in MEMBERSHIP_KEYS if k in raw}
            )
            if contact.contact_id != contact_id:
                raise ValueError("Contact binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned invalid or mismatched contact memberships.") from None
        result = ContactOrganisations(
            contact_id=contact_id,
            primary_organisation_id=contact.primary_organisation_id,
            membership_ids=contact.organisation_ids,
            limit=page.limit,
            offset=page.offset,
        )
        if "primary_organisation_id" in contact.model_fields_set:
            if contact.primary_organisation_id:
                primary = await self._resolve_organisation(contact.primary_organisation_id)
                result.primary_status = primary.status
                result.primary_organisation = primary.organisation
            else:
                result.primary_status = "not_assigned"
        if contact.organisation_ids is not None:
            result.memberships_status = "listed"
            other_ids = sorted(set(contact.organisation_ids) - {contact.primary_organisation_id})
            selected = other_ids[page.offset : page.offset + page.limit]
            result.other_organisations = [await self._resolve_organisation(i) for i in selected]
            result.count = len(selected)
            result.has_more = page.offset + page.limit < len(other_ids)
        return result
