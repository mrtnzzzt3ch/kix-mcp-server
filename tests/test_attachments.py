"""Synthetic attachment metadata only; legacy migration gate and no download paths."""

import json

import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.config import KixSettings
from kix_mcp_server.server import create_server


@pytest.fixture
def attachment_api(monkeypatch):
    from kix_mcp_server.api.attachments import AttachmentClient

    state = dict(
        requests=[],
        body={
            "Attachment": [
                dict(
                    ID=2,
                    Filename="test.pdf",
                    ContentType="application/pdf",
                    FilesizeRaw=12,
                    Content="PRIVATE",
                    ContentToken="PRIVATE",
                )
            ]
        },
        status=200,
    )

    def handler(r):
        state["requests"].append(r)
        if r.url.path.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if r.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(state["status"], json=state["body"])

    settings = KixSettings(
        base_url="https://example.invalid/api/v1", username="reader", password="synthetic"
    )

    def factory(settings=settings):
        return AttachmentClient(settings, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("kix_mcp_server.tools.attachments.AttachmentClient", factory)
    for key, value in dict(
        BASE_URL="https://example.invalid/api/v1",
        USERNAME="reader",
        PASSWORD="synthetic",
        ATTACHMENTS_ENABLED="true",
    ).items():
        monkeypatch.setenv("KIX_" + key, value)
    return state, factory


async def test_discovery_and_metadata(attachment_api):
    state, _ = attachment_api
    async with Client(create_server()) as client:
        assert "kix_list_ticket_article_attachments" in {t.name for t in await client.list_tools()}
        result = (
            await client.call_tool(
                "kix_list_ticket_article_attachments",
                dict(ticket_id=1, article_id=3, limit=5, offset=10),
            )
        ).structured_content
    assert result == dict(
        ticket_id=1,
        article_id=3,
        attachments=[
            dict(
                attachment_id=2, filename="test.pdf", content_type="application/pdf", size_bytes=12
            )
        ],
        count=1,
        limit=5,
        offset=10,
    )
    assert "PRIVATE" not in json.dumps(result)
    gets = [r for r in state["requests"] if r.method == "GET"]
    assert len(gets) == 1
    assert gets[0].url.path == "/api/v1/tickets/1/articles/3/attachments"
    assert dict(gets[0].url.params) == dict(
        fields="Attachment.ID,Attachment.Filename,Attachment.ContentType,Attachment.FilesizeRaw",
        sort="Attachment.ID:numeric",
        limit="5",
        offset="10",
    )


async def test_default_gate_before_credentials_or_network():
    from kix_mcp_server.tools.attachments import kix_list_ticket_article_attachments

    with pytest.raises(ToolError, match="disabled locally"):
        await kix_list_ticket_article_attachments(1, 3)


async def test_client_rechecks_policy_before_get(attachment_api, monkeypatch):
    state, factory = attachment_api
    async with factory() as client:
        monkeypatch.setenv("KIX_ATTACHMENTS_ENABLED", "false")
        with pytest.raises(KixError, match="disabled locally"):
            await client.list_attachments(1, 3)
    assert [r.method for r in state["requests"]] == ["POST", "DELETE"]


@pytest.mark.parametrize(
    "args", [dict(ticket_id=True), dict(article_id="3"), dict(limit=0), dict(offset=-1)]
)
async def test_mcp_validation_before_auth(attachment_api, args):
    state, _ = attachment_api
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_list_ticket_article_attachments",
            dict(ticket_id=1, article_id=3) | args,
            raise_on_error=False,
        )
        assert result.is_error
    assert state["requests"] == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"Attachment": None},
        {"Attachment": {}},
        {"Attachment": [dict(ID=True)]},
        {"Attachment": [dict(ID=0)]},
        {"Attachment": [dict(ID="2")]},
        {"Attachment": [dict(ID=2, FilesizeRaw=-1)]},
        {"Attachment": [dict(ID=2, Filename=17)]},
        {"Attachment": [dict(ID=2), dict(ID=2)]},
        {"Attachment": [dict(ID=3), dict(ID=2)]},
        {"Attachment": [dict(ID=1), dict(ID=2), dict(ID=3)]},
    ],
)
async def test_invalid_metadata_is_redacted(attachment_api, body):
    state, factory = attachment_api
    state["body"] = body
    async with factory() as c:
        with pytest.raises(KixError, match="invalid attachment metadata"):
            await c.list_attachments(1, 3, limit=2)


async def test_empty_and_optional(attachment_api):
    state, factory = attachment_api
    async with factory() as c:
        state["body"] = {"Attachment": []}
        assert (await c.list_attachments(1, 3)).count == 0
        state["body"] = {"Attachment": [dict(ID=2)]}
        row = (await c.list_attachments(1, 3)).attachments[0]
        assert row.filename is row.content_type is row.size_bytes is None


@pytest.mark.parametrize(
    "args",
    [
        dict(ticket_id=True),
        dict(article_id="3"),
        dict(ticket_id=0),
        dict(article_id=-1),
        dict(limit=101),
        dict(offset=-1),
        dict(limit=True),
    ],
)
async def test_invalid_query_before_get(attachment_api, args):
    state, factory = attachment_api
    async with factory() as c:
        with pytest.raises(KixError):
            await c.list_attachments(**(dict(ticket_id=1, article_id=3) | args))
    assert not [r for r in state["requests"] if r.method == "GET"]


@pytest.mark.parametrize("status", [401, 403, 404, 500])
async def test_http_errors_not_empty_success(attachment_api, status):
    state, _ = attachment_api
    state["status"] = status
    async with Client(create_server()) as c:
        result = await c.call_tool(
            "kix_list_ticket_article_attachments",
            dict(ticket_id=1, article_id=3),
            raise_on_error=False,
        )
        assert result.is_error


async def test_invalid_policy_redacted(monkeypatch):
    from kix_mcp_server.tools.attachments import kix_list_ticket_article_attachments

    monkeypatch.setenv("KIX_ATTACHMENTS_ENABLED", "PRIVATE")
    with pytest.raises(
        ToolError, match="Invalid attachment query or local reader configuration"
    ) as error:
        await kix_list_ticket_article_attachments(1, 3)
    assert "PRIVATE" not in str(error.value)
