"""Fixed ticket catalog discovery: routes, projection, partial access and MCP contract."""

import httpx
import pytest
from fastmcp import Client

from kix_mcp_server.server import create_server

ROUTES = {
    "queues": ("Queue", "QueueID", "Fullname"),
    "states": ("TicketState", "ID", "Name"),
    "priorities": ("Priority", "ID", "Name"),
    "types": ("TicketType", "ID", "Name"),
}


def item(kind, number, name="Synthetic"):
    _, id_field, name_field = ROUTES[kind]
    return {id_field: number, name_field: name, "ValidID": 1, "Comment": "private"}


@pytest.fixture
def catalog(monkeypatch):
    from kix_mcp_server.api.ticket_catalogs import TicketCatalogClient

    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1", USERNAME="reader", PASSWORD="synthetic"
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    state = dict(requests=[], items={}, status={})

    def handler(request):
        state["requests"].append(request)
        if request.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        assert request.method == "GET"
        kind = request.url.path.rsplit("/", 1)[-1]
        envelope = ROUTES[kind][0]
        items = state["items"].get(kind, [item(kind, 1)])
        return httpx.Response(state["status"].get(kind, 200), json={envelope: items})

    monkeypatch.setattr(
        "kix_mcp_server.tools.ticket_catalogs.TicketCatalogClient",
        lambda settings: TicketCatalogClient(settings, transport=httpx.MockTransport(handler)),
    )
    return state


async def call(arguments=None):
    async with Client(create_server(modules=("tickets",))) as client:
        assert "kix_list_ticket_catalogs" in {t.name for t in await client.list_tools()}
        return await client.call_tool(
            "kix_list_ticket_catalogs", arguments or {}, raise_on_error=False
        )


def gets(state):
    return [r for r in state["requests"] if r.method == "GET"]


async def test_four_fixed_gets_in_one_session_with_minimal_projection(catalog):
    catalog["items"]["queues"] = [item("queues", "2", "Infra::Netz"), item("queues", 1, "Desk")]
    result = await call()
    assert not result.is_error
    data = result.structured_content
    assert data["queues"]["entries"] == [
        {"id": 1, "name": "Desk", "valid_id": 1},
        {"id": 2, "name": "Infra::Netz", "valid_id": 1},
    ]
    assert [data[kind]["status"] for kind in ROUTES] == ["ok"] * 4
    assert "private" not in str(data)
    assert [r.url.path.removeprefix("/api/v1/system/ticket/") for r in gets(catalog)] == list(
        ROUTES
    )
    for request, (kind, (envelope, id_field, name_field)) in zip(
        gets(catalog), ROUTES.items(), strict=True
    ):
        assert dict(request.url.params) == {
            "limit": "101",
            "offset": "0",
            "fields": f"{envelope}.{id_field},{envelope}.{name_field},{envelope}.ValidID",
            "sort": f"{envelope}.{id_field}:numeric",
        }, kind
    assert [r.method for r in catalog["requests"]] == ["POST", *["GET"] * 4, "DELETE"]


async def test_more_than_one_page_is_marked_and_offset_is_forwarded(catalog):
    catalog["items"]["queues"] = [item("queues", n) for n in range(1, 102)]
    data = (await call({"offset": 100})).structured_content
    assert data["offset"] == 100 and data["queues"]["has_more"] is True
    assert len(data["queues"]["entries"]) == 100 and data["states"]["has_more"] is False
    assert {r.url.params["offset"] for r in gets(catalog)} == {"100"}


@pytest.mark.parametrize(("status", "right"), [(403, "READ on /system/ticket/types"), (404, None)])
async def test_denied_catalog_is_unavailable_and_the_others_remain(catalog, status, right):
    catalog["status"]["types"] = status
    data = (await call()).structured_content
    assert data["types"] == {
        "status": "unavailable",
        "entries": [],
        "has_more": False,
        "missing_right": right,
    }
    assert data["queues"]["status"] == "ok" and data["queues"]["missing_right"] is None


async def test_all_catalogs_forbidden_names_the_missing_rights(catalog):
    catalog["status"] = dict.fromkeys(ROUTES, 403)
    result = await call()
    assert result.is_error
    text = result.content[0].text
    assert "READ on /system/ticket," in text
    for kind in ROUTES:
        assert f"/system/ticket/{kind}" in text


async def test_all_catalogs_missing_keeps_the_http_error(catalog):
    catalog["status"] = dict.fromkeys(ROUTES, 404)
    result = await call()
    assert result.is_error and "READ on" not in result.content[0].text


@pytest.mark.parametrize("status", [401, 500])
async def test_session_or_server_failure_aborts(catalog, status):
    catalog["status"]["states"] = status
    result = await call()
    assert result.is_error
    assert len(gets(catalog)) == 2 and catalog["requests"][-1].method == "DELETE"


@pytest.mark.parametrize(
    "items",
    [
        [item("states", 1), item("states", 1)],
        [item("states", 0)],
        [item("states", "01")],
        [{"Name": "missing id"}],
        [{"ID": 1, "Name": "", "ValidID": 1}],
        ["PRIVATE"],
        "PRIVATE",
        [item("states", n) for n in range(1, 103)],
    ],
)
async def test_invalid_pages_are_rejected_without_leaking(catalog, items):
    catalog["items"]["states"] = items
    result = await call()
    assert result.is_error and "PRIVATE" not in result.content[0].text


@pytest.mark.parametrize("arguments", [{"offset": -1}, {"offset": True}, {"search": "x"}])
async def test_invalid_arguments_make_no_requests(catalog, arguments):
    assert (await call(arguments)).is_error
    assert catalog["requests"] == []


async def test_missing_reader_configuration_is_a_safe_error():
    result = await call()
    assert result.is_error and "configuration" in result.content[0].text.lower()


@pytest.mark.parametrize("offset", [-1, True, "0"])
async def test_client_rejects_invalid_offset_before_any_request(offset):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.api.ticket_catalogs import TicketCatalogClient
    from kix_mcp_server.config import KixSettings

    client = TicketCatalogClient(
        KixSettings(base_url="https://example.invalid/api/v1", username="r", password="synthetic")
    )
    with pytest.raises(KixError):
        await client.list_catalogs(offset=offset)
