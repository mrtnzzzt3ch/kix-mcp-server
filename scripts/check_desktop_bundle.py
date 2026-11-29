"""Check the real bundle, official pinned schema and extracted STDIO launch."""

import argparse
import asyncio
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
import urllib.request
import zipfile
from pathlib import Path

import jsonschema
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_URL = (
    "https://raw.githubusercontent.com/modelcontextprotocol/mcpb/"
    "70fe3b34cd6dff1b3bba046638edc72a6467a4fb/schemas/mcpb-manifest-v0.4.schema.json"
)
SCHEMA_SHA256 = "9e4fa3cdc4ae3872b3d76dd538a2517c4e9cf43a7ea2707819e11aedce09ee69"


async def check(schema_path: Path | None):
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    bundle = ROOT / "dist" / f"kix-mcp-server-{version}.mcpb"
    if schema_path:
        raw = schema_path.read_bytes()
    else:
        with urllib.request.urlopen(SCHEMA_URL, timeout=20) as response:
            raw = response.read(100000)
    assert hashlib.sha256(raw).hexdigest() == SCHEMA_SHA256, "Pinned schema checksum mismatch"
    schema = json.loads(raw)
    uv = os.environ.get("KIX_BUILD_UV") or shutil.which("uv")
    assert uv, "uv not found"
    with tempfile.TemporaryDirectory(prefix="kix-installed-") as temporary:
        stage = Path(temporary)
        wheel_name = f"kix_mcp_server-{version}-py3-none-any.whl"
        with zipfile.ZipFile(bundle) as archive:
            assert sorted(archive.namelist()) == sorted(
                [
                    "manifest.json",
                    "pyproject.toml",
                    "uv.lock",
                    "server/main.py",
                    "wheels/" + wheel_name,
                ]
            )
            manifest = json.loads(archive.read("manifest.json"))
            jsonschema.Draft7Validator(schema).validate(manifest)
            assert manifest["version"] == version
            lock = tomllib.loads(archive.read("uv.lock").decode())
            assert not any(p["name"] == "kix-systemanalyse-adapter" for p in lock["package"])
            assert not any(p["name"] in ("pytest", "ruff", "pytest-cov") for p in lock["package"])
            with zipfile.ZipFile(io.BytesIO(archive.read("wheels/" + wheel_name))) as wheel:
                assert not any(
                    name.endswith(".env") or "kix_systemanalyse_adapter" in name
                    for name in wheel.namelist()
                )
            archive.extractall(stage)
        # Deliberately create runtime outside checkout and install only the artifact's lock.
        environment = {
            key: value for key, value in os.environ.items() if not key.startswith("KIX_")
        }
        environment.pop("UV_PROJECT_ENVIRONMENT", None)
        environment.pop("VIRTUAL_ENV", None)
        subprocess.run(
            [uv, "sync", "--locked", "--no-dev", "--offline", "--directory", str(stage)],
            env=environment,
            check=True,
        )
        environment.update(
            KIX_DESKTOP_CONTEXT="bundle-smoke",
            KIX_DESKTOP_BASE_URL="https://synthetic.example.invalid/api/v1",
            KIX_DESKTOP_USERNAME="synthetic-reader",
            KIX_DESKTOP_PASSWORD="synthetic-only-not-a-real-secret",
        )
        config = manifest["server"]["mcp_config"]
        args = [arg.replace("${__dirname}", str(stage)) for arg in config["args"]]
        # Invalid .env must not break local diagnostics or feed the Desktop reader.
        (stage / ".env").write_text("KIX_MCP_MODULES=not-json\nKIX_PASSWORD=wrong\n")
        transport = StdioTransport(command=uv, args=args, env=environment, keep_alive=False)
        async with Client(transport, timeout=30) as client:
            names = {tool.name for tool in await client.list_tools()}
            assert len(names) == 25
            assert not any("prepare" in name or "create" in name for name in names)
            info = (await client.call_tool("server_info", {})).structured_content
            assert info["version"] == version and info["transport"] == "stdio"
            assert info["context"]["context_id"] == "bundle-smoke"
            assert info["context"]["business_writes"] == "blocked"
            assert info["kix_connection"] == "not_checked"
        print("MCPB: pinned schema, allowlist, locked runtime, 25-tool STDIO discovery/info OK.")
        print("No KIX request or Claude GUI installation was performed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, help="Offline copy of the pinned official schema")
    asyncio.run(check(parser.parse_args().schema))
