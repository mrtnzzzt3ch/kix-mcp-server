"""Fixed writer-side contact check (D2b step 2): ID/ValidID only, no names, email or includes."""

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.models.asset_contact_writes import ContactError, ContactRef

FIELDS = "Contact.ID,Contact.ValidID"


class ContactReferenceMixin:
    async def get_contact_ref(self, contact_id: int) -> ContactRef:
        if type(contact_id) is not int or not 0 < contact_id <= 9999999999:
            raise ContactError("Contact reference requires a canonical positive contact ID.")
        data = await request_json(
            self._http,
            "GET",
            f"contacts/{contact_id}",
            headers=self._headers(),
            params={"fields": FIELDS},
        )
        raw = data.get("Contact")
        try:
            if not isinstance(raw, dict):
                raise TypeError
            ref = ContactRef(contact_id=raw["ID"], valid_id=raw.get("ValidID"))
        except (KeyError, ValueError, TypeError):
            raise KixError("KIX returned invalid contact reference metadata.") from None
        if ref.contact_id != contact_id:
            raise KixError("KIX returned a different contact ID.")
        return ref
