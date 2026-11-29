"""Allowlisted contact reads and bounded, explicit ticket-party resolution."""

import json

from pydantic import ValidationError

from kix_mcp_server.api.errors import KixError, KixHTTPError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.api.session import SessionClient
from kix_mcp_server.contact_config import check_email
from kix_mcp_server.models.contacts import (
    ContactPage,
    ContactPageRequest,
    ContactSearch,
    ContactSummary,
    OrganisationSummary,
    TicketContactBindings,
    TicketContactContext,
)

CONTACT_KEYS = ("ID", "Fullname", "PrimaryOrganisationID", "OrganisationIDs", "ValidID")


def positive_id(value: int) -> None:
    if type(value) is not int or value < 1:
        raise KixError("Expected a positive integer ID.")


def contact_fields(include_email: bool) -> str:
    check_email(include_email)
    return ",".join("Contact." + k for k in (*CONTACT_KEYS, *(("Email",) if include_email else ())))


def parse_contact(raw: dict, include_email: bool) -> ContactSummary:
    if not isinstance(raw, dict):
        raise ValueError("Expected a contact object")
    keys = (*CONTACT_KEYS, *(("Email",) if include_email else ()))
    # Do not trust an installation to honour fields: discard unsolicited personal data locally.
    projected = {key: raw[key] for key in keys if key in raw}
    return ContactSummary.model_validate(projected).model_copy(
        update={"email_included": include_email}
    )


class ContactClient(SessionClient):
    async def list_contacts(self, *, limit=10, offset=0, include_email=False) -> ContactPage:
        try:
            page = ContactPageRequest(limit=limit, offset=offset)
        except ValidationError:
            raise KixError("Expected limit 1..100 and non-negative integer offset.") from None
        return await self._contact_page(page, include_email=include_email)

    async def search_contacts(self, search: ContactSearch, *, include_email=False) -> ContactPage:
        return await self._contact_page(search, include_email=include_email)

    async def _contact_page(self, page, *, include_email) -> ContactPage:
        params = dict(
            limit=page.limit,
            offset=page.offset,
            fields=contact_fields(include_email),
            sort="Contact.ID:numeric",
        )
        if isinstance(page, ContactSearch):
            params["search"] = json.dumps(page.to_search(), separators=(",", ":"))
        data = await request_json(
            self._http, "GET", "contacts", headers=self._headers(), params=params
        )
        try:
            raw = data["Contact"]
            if not isinstance(raw, list) or len(raw) > page.limit:
                raise ValueError("Invalid contact page")
            contacts = [parse_contact(item, include_email) for item in raw]
            ids = [item.contact_id for item in contacts]
            if ids != sorted(set(ids)):
                raise ValueError("Duplicate or unsorted contacts")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid contact page.") from None
        return ContactPage(
            contacts=contacts, count=len(contacts), limit=page.limit, offset=page.offset
        )

    async def get_contact(self, contact_id: int, *, include_email=False) -> ContactSummary:
        positive_id(contact_id)
        data = await request_json(
            self._http,
            "GET",
            f"contacts/{contact_id}",
            headers=self._headers(),
            params={"fields": contact_fields(include_email)},
        )
        try:
            contact = parse_contact(data["Contact"], include_email)
            if contact.contact_id != contact_id:
                raise ValueError("Contact binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or mismatched contact.") from None
        return contact

    async def _get_organisation(self, organisation_id: int) -> OrganisationSummary:
        data = await request_json(
            self._http,
            "GET",
            f"organisations/{organisation_id}",
            headers=self._headers(),
            params={"fields": "Organisation.ID,Organisation.Name,Organisation.Number"},
        )
        try:
            result = OrganisationSummary.model_validate(data["Organisation"])
            if result.organisation_id != organisation_id:
                raise ValueError("Organisation binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned an invalid or mismatched organisation.") from None
        return result

    async def get_ticket_contact(
        self, ticket_id: int, *, include_email=False
    ) -> TicketContactContext:
        positive_id(ticket_id)
        check_email(include_email)
        data = await request_json(
            self._http,
            "GET",
            f"tickets/{ticket_id}",
            headers=self._headers(),
            params={"fields": "Ticket.TicketID,Ticket.ContactID,Ticket.OrganisationID"},
        )
        try:
            bindings = TicketContactBindings.model_validate(data["Ticket"])
            if bindings.ticket_id != ticket_id:
                raise ValueError("Ticket binding changed")
        except (KeyError, ValueError):
            raise KixError("KIX returned invalid or mismatched ticket relationships.") from None
        result = TicketContactContext(**bindings.model_dump())
        for kind in ("contact", "organisation"):
            key = kind + "_id"
            if key not in bindings.model_fields_set:
                continue
            object_id = getattr(bindings, key)
            if not object_id:
                setattr(result, kind + "_status", "not_assigned")
                continue
            try:
                value = (
                    await self.get_contact(object_id, include_email=include_email)
                    if kind == "contact"
                    else await self._get_organisation(object_id)
                )
            except KixError as error:
                if not isinstance(error, KixHTTPError) or error.status_code not in (403, 404):
                    raise
                setattr(result, kind + "_status", "unavailable")
            else:
                setattr(result, kind, value)
                setattr(result, kind + "_status", "resolved")
        return result
