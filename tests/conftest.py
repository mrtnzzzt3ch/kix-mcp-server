"""Isolate every test from developer credentials, .env files and real HTTP."""

import os

import httpx
import pytest


@pytest.fixture(autouse=True)
def isolate_configuration_and_network(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for key in tuple(os.environ):
        if key.startswith("KIX_"):
            monkeypatch.delenv(key)

    from kix_mcp_server import context
    from kix_mcp_server.context import get_context

    monkeypatch.setattr(context, "_desktop_context", None)
    get_context.cache_clear()
    from kix_mcp_server import workbench_config

    monkeypatch.setattr(workbench_config, "_active", None)

    async def forbidden_http(*args, **kwargs):
        pytest.fail("Tests must use MockTransport, never a real HTTP connection")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", forbidden_http)
    yield
    get_context.cache_clear()
