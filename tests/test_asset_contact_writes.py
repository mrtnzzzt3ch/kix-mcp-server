"""D2b step 1: neutral contact-write models only; not wired into writers or settings yet."""

import pydantic
import pytest

from kix_mcp_server.models.asset_contact_writes import (
    ContactDisplay,
    ContactError,
    ContactFieldPolicy,
    ContactGuard,
    ContactRef,
    ContactSelection,
    contact_display,
    contact_id,
    contact_valid,
)

SHA = "a" * 64


@pytest.mark.parametrize("value", [1, 42, 9999999999, "1", "42", "9999999999"])
def test_contact_id_accepts_canonical_positive_ids(value):
    assert contact_id(value) == int(value)


@pytest.mark.parametrize(
    "value",
    [0, -1, 10**10, True, False, 1.0, None, "", "0", "01", " 1", "1 ", "+1", "١", "1e3", [1]],
)
def test_contact_id_rejects_everything_else_without_raw_value(value):
    with pytest.raises(ContactError) as error:
        contact_id(value)
    assert str(error.value) == "Contact reference requires a canonical positive contact ID."


@pytest.mark.parametrize("value", [7, 9999999999])
def test_selection_is_strict_positive_integer(value):
    assert ContactSelection(contact_id=value).contact_id == value


@pytest.mark.parametrize("value", [0, -3, 10**10, "7", True, 7.0, None])
def test_selection_rejects_text_bool_float_null_and_bounds(value):
    with pytest.raises(pydantic.ValidationError):
        ContactSelection(contact_id=value)


def test_selection_rejects_extra_fields_and_names():
    with pytest.raises(pydantic.ValidationError):
        ContactSelection(contact_id=7, name="Synthetic Person")
    with pytest.raises(pydantic.ValidationError):
        ContactSelection.model_validate({"email": "synthetic@example.invalid"})


def test_field_policy_requires_unique_bounded_ids():
    assert ContactFieldPolicy(contact_ids=[3, 1]).contact_ids == [3, 1]
    for ids in ([], [1, 1], list(range(1, 102)), ["1"], [0]):
        with pytest.raises(pydantic.ValidationError):
            ContactFieldPolicy(contact_ids=ids)
    with pytest.raises(pydantic.ValidationError):
        ContactFieldPolicy(contact_ids=[1], names=["x"])


def test_validity_is_conservative_validid_one_only():
    assert contact_valid(ContactRef(contact_id=5, valid_id=1))
    assert not contact_valid(ContactRef(contact_id=5, valid_id=2))
    assert not contact_valid(ContactRef(contact_id=5, valid_id=None))
    assert not contact_valid(ContactRef(contact_id=5, valid_id=0))


def test_ref_has_no_name_or_email_fields():
    assert set(ContactRef.model_fields) == {"contact_id", "valid_id"}
    with pytest.raises(pydantic.ValidationError):
        ContactRef(contact_id=5, valid_id=1, fullname="Synthetic")
    with pytest.raises(pydantic.ValidationError):
        ContactRef(contact_id=5, valid_id=-1)


def test_display_status_from_bound_reference():
    assert contact_display(ContactRef(contact_id=5, valid_id=1)) == ContactDisplay(
        contact_id=5, valid_id=1, status="available"
    )
    assert contact_display(ContactRef(contact_id=6, valid_id=2)).status == "invalid"
    assert set(ContactDisplay.model_fields) == {"contact_id", "valid_id", "status"}
    assert ContactDisplay(status="missing").contact_id is None
    with pytest.raises(pydantic.ValidationError):
        ContactDisplay(status="valid")


def test_guard_bounds_and_digest_relevant_dump():
    after = {f"G.C{i}": [ContactRef(contact_id=i + 1, valid_id=1)] for i in range(20)}
    guard = ContactGuard(policy_sha256=SHA, after=after)
    assert guard.before == {}
    assert guard.model_dump(mode="json")["after"]["G.C0"] == [{"contact_id": 1, "valid_id": 1}]
    with pytest.raises(pydantic.ValidationError):
        ContactGuard(policy_sha256=SHA, after={})
    with pytest.raises(pydantic.ValidationError):
        ContactGuard(
            policy_sha256=SHA,
            after={**after, "G.X": [ContactRef(contact_id=99, valid_id=1)]},
        )
    with pytest.raises(pydantic.ValidationError):
        ContactGuard(policy_sha256="A" * 64, after={"G.C": [ContactRef(contact_id=1, valid_id=1)]})
    with pytest.raises(pydantic.ValidationError):
        ContactGuard(
            policy_sha256=SHA,
            after={"G.C": [ContactRef(contact_id=1, valid_id=1)]},
            before={f"G.B{i}": [ContactDisplay(status="missing")] for i in range(21)},
        )


def test_guard_is_immutable():
    guard = ContactGuard(policy_sha256=SHA, after={"G.C": [ContactRef(contact_id=1, valid_id=1)]})
    with pytest.raises(pydantic.ValidationError):
        guard.policy_sha256 = "b" * 64


def test_wired_fields_default_empty_and_excluded():
    from kix_mcp_server.asset_config import AssetWriteSettings
    from kix_mcp_server.models.asset_writes import AssetProposal

    assert AssetProposal.model_fields["contact_guard"].default is None
    assert AssetWriteSettings.model_fields["asset_contact_fields"].default_factory() == {}


# --- step 2: fixed writer-side contact check, GET contacts/{id} with ID/ValidID only ---

import httpx  # noqa: E402
from pydantic import SecretStr  # noqa: E402


def contact_client(handler):
    from kix_mcp_server.api.asset_contact_refs import ContactReferenceMixin
    from kix_mcp_server.api.session import SessionClient
    from kix_mcp_server.config import KixSettings

    class Client(SessionClient, ContactReferenceMixin):
        pass

    client = Client(
        KixSettings(
            base_url="https://example.invalid/api/v1", username="writer", password="synthetic"
        ),
        transport=httpx.MockTransport(handler),
    )
    client._token = SecretStr("synthetic-token")
    return client


async def test_contact_ref_uses_fixed_minimal_projection():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(
            200, json={"Contact": {"ID": 7, "ValidID": 1, "Fullname": "Synthetic"}}
        )

    client = contact_client(handler)
    try:
        assert await client.get_contact_ref(7) == ContactRef(contact_id=7, valid_id=1)
    finally:
        await client._http.aclose()
    (request,) = seen
    assert request.method == "GET"
    assert request.url.path == "/api/v1/contacts/7"
    assert dict(request.url.params) == {"fields": "Contact.ID,Contact.ValidID"}


async def test_contact_ref_missing_validid_is_kept_unknown_and_not_valid():
    client = contact_client(lambda r: httpx.Response(200, json={"Contact": {"ID": 7}}))
    try:
        ref = await client.get_contact_ref(7)
    finally:
        await client._http.aclose()
    assert ref.valid_id is None and not contact_valid(ref)


@pytest.mark.parametrize(
    "body",
    [
        {"Contact": {"ID": 8, "ValidID": 1}},
        {"Contact": {"ID": "7", "ValidID": 1}},
        {"Contact": {"ID": 7, "ValidID": "1"}},
        {"Contact": {"ValidID": 1}},
        {"Contact": [{"ID": 7, "ValidID": 1}]},
        {},
    ],
)
async def test_contact_ref_rejects_mismatched_or_malformed_response(body):
    from kix_mcp_server.api.errors import KixError

    client = contact_client(lambda r: httpx.Response(200, json=body))
    try:
        with pytest.raises(KixError) as error:
            await client.get_contact_ref(7)
    finally:
        await client._http.aclose()
    assert "Synthetic" not in str(error.value)


@pytest.mark.parametrize("status", [401, 403, 404])
async def test_contact_ref_keeps_http_status_for_caller_decision(status):
    from kix_mcp_server.api.errors import KixHTTPError

    client = contact_client(lambda r: httpx.Response(status, json={}))
    try:
        with pytest.raises(KixHTTPError) as error:
            await client.get_contact_ref(7)
    finally:
        await client._http.aclose()
    assert error.value.status_code == status


@pytest.mark.parametrize("value", [0, "7", True, None, 10**10])
async def test_contact_ref_rejects_bad_id_before_request(value):
    seen = []
    client = contact_client(lambda r: seen.append(r) or httpx.Response(500))
    try:
        with pytest.raises(ContactError):
            await client.get_contact_ref(value)
    finally:
        await client._http.aclose()
    assert not seen
