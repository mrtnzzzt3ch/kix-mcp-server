"""Writer discovery is disjoint; every business operation still needs local policy/approval."""

import json

import pytest
from fastmcp import Client
from test_mcp_creation import ARGS
from test_mcp_creation import creation as creation_fixture
from test_workbench_storage import policy

from kix_mcp_server.desktop_writer import bootstrap, main

creation = creation_fixture


def configure(tmp_path, monkeypatch, *, profile=True):
    root = tmp_path / "workspace"
    monkeypatch.setattr("kix_mcp_server.workbench_config.default_root", lambda: root)
    monkeypatch.setenv("KIX_WORKBENCH_CONTEXT", "lab")
    monkeypatch.setenv("KIX_WORKBENCH_PASSWORD", "synthetic-secret")
    if profile:
        path = tmp_path / "profile.json"
        path.write_text(json.dumps(policy()))
        path.chmod(0o600)
        monkeypatch.setenv("KIX_WORKBENCH_PROFILE", str(path))
    return root


async def test_writer_only_discovery_and_local_info_without_profile(tmp_path, monkeypatch):
    root = configure(tmp_path, monkeypatch, profile=False)
    monkeypatch.setenv("KIX_WRITE_ENABLED", "true")
    monkeypatch.setenv("KIX_MCP_MODULES", "PRIVATE invalid")
    async with Client(bootstrap()) as client:
        names = {t.name for t in await client.list_tools()}
        assert len(names) == 13 and "server_info" not in names and "kix_writer_info" in names
        assert not any(n.startswith("kix_list") or "approve" in n for n in names)
        info = (await client.call_tool("kix_writer_info", {})).structured_content
        assert info["profile"] == "missing" and info["context_id"] == "lab"
        assert info["approval"] == "independent_local_review_required"
        assert "synthetic-secret" not in json.dumps(info)
        blocked = await client.call_tool("kix_prepare_ticket", ARGS, raise_on_error=False)
        assert blocked.is_error
    assert (root / "launcher/lab/KIX Freigabe.command").exists()
    import os

    assert not any(key.startswith("KIX_WORKBENCH_") for key in os.environ)


async def test_writer_mcp_prepare_and_independent_approval(creation, tmp_path, monkeypatch):
    configure(tmp_path, monkeypatch)
    from kix_mcp_server.writes.service import approve_plan

    async with Client(bootstrap()) as client:
        proposal = (await client.call_tool("kix_prepare_ticket", ARGS)).structured_content
        assert proposal["local_binding"]["context_id"] == "lab"
        args = {k: proposal[k] for k in ("plan_id", "sha256")}
        assert (await client.call_tool("kix_create_ticket", args, raise_on_error=False)).is_error
        assert creation["requests"] == []
        approve_plan(**args)
        assert (await client.call_tool("kix_create_ticket", args)).structured_content[
            "ticket_id"
        ] == 7


def test_main_static_error_and_stdio(monkeypatch, tmp_path, capsys):
    configure(tmp_path, monkeypatch)
    monkeypatch.setenv("KIX_WORKBENCH_CONTEXT", "PRIVATE invalid")
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2 and "PRIVATE" not in capsys.readouterr().err


def test_main_runs_without_banner(monkeypatch, tmp_path):
    from fastmcp import FastMCP

    configure(tmp_path, monkeypatch)
    seen = []
    monkeypatch.setattr(FastMCP, "run", lambda self, **kwargs: seen.append(kwargs))
    main()
    assert seen == [dict(transport="stdio", show_banner=False)]


async def test_research_and_writer_names_do_not_overlap(tmp_path, monkeypatch):
    from kix_mcp_server.desktop import DESKTOP_MODULES
    from kix_mcp_server.server import create_server

    async with Client(create_server(modules=DESKTOP_MODULES)) as reader:
        reader_names = {t.name for t in await reader.list_tools()}
    configure(tmp_path, monkeypatch)
    async with Client(bootstrap()) as writer:
        writer_names = {t.name for t in await writer.list_tools()}
    assert len(reader_names) == 29 and len(writer_names) == 13
    assert reader_names.isdisjoint(writer_names)
