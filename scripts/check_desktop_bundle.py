"""Check the real bundle, official pinned schema and extracted STDIO launch."""

import argparse
import asyncio
import hashlib
import io
import json
import os
import pty
import select
import shutil
import subprocess
import tempfile
import time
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
SCHEMA_SHA256 = "068557824c651d6d49b86ad132adeafe62ca788d918b3e1e2b224bf0f91320fd"


async def check(schema_path: Path | None, kind="research"):
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    name = "kix-mcp-writer" if kind == "writer" else "kix-mcp-server"
    bundle = ROOT / "dist" / f"{name}-{version}.mcpb"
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
        stage = Path(temporary).resolve()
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
        if kind == "writer":
            home = stage / "synthetic-home"
            home.mkdir(mode=0o700)
            environment.update(
                HOME=str(home),
                UV_PYTHON=str(stage / ".venv/bin/python"),
                KIX_WORKBENCH_CONTEXT="bundle-smoke",
                KIX_WORKBENCH_PASSWORD="synthetic-only-not-a-real-secret",
            )
        else:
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
            assert len(names) == (11 if kind == "writer" else 25)
            if kind == "writer":
                assert "server_info" not in names and not any("approve" in n for n in names)
                info = (await client.call_tool("kix_writer_info", {})).structured_content
                assert info["profile"] == "missing"
                helper = Path(info["helper_path"])
            else:
                assert not any("prepare" in name or "create" in name for name in names)
                info = (await client.call_tool("server_info", {})).structured_content
                assert info["context"]["context_id"] == "bundle-smoke"
                assert info["context"]["business_writes"] == "blocked"
            assert info["version"] == version and info["transport"] == "stdio"
            assert info["kix_connection"] == "not_checked"
        if kind == "writer":
            # Run the installed helper through an actual TTY, without invoking a global uv/Python.
            assert "synthetic-only-not-a-real-secret" not in helper.read_text()
            master, slave = pty.openpty()
            process = subprocess.Popen(
                [str(helper)], stdin=slave, stdout=slave, stderr=slave, env=environment
            )
            os.close(slave)
            transcript = b""
            try:
                os.write(
                    master, b"1\nhttps://synthetic.example.invalid/api/v1\nsynthetic-writer\n\nja\n"
                )
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    ready, _, _ = select.select([master], [], [], 0.2)
                    if ready:
                        try:
                            chunk = os.read(master, 65536)
                        except OSError:
                            break
                        if not chunk:
                            break
                        transcript += chunk
                    elif process.poll() is not None:
                        break
                assert process.wait(timeout=5) == 0, transcript.decode(errors="replace")
                assert b"Profil gespeichert" in transcript
            finally:
                os.close(master)
                if process.poll() is None:
                    process.kill()
                    process.wait()
            async with Client(
                StdioTransport(command=uv, args=args, env=environment, keep_alive=False), timeout=30
            ) as client:
                info = (await client.call_tool("kix_writer_info", {})).structured_content
                assert info["profile"] == "present_not_validated"
                result = await client.call_tool(
                    "kix_prepare_ticket",
                    dict(
                        title="Synthetic",
                        body="Synthetic",
                        queue_id=1,
                        state_id=2,
                        priority_id=3,
                        type_id=1,
                    ),
                    raise_on_error=False,
                )
                assert result.is_error and "disabled" in result.content[0].text
        print(f"{kind}: schema/allowlist/locked runtime/real STDIO OK.")
        print("Writer helper uses synthetic offline setup only. No KIX or Claude GUI test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, help="Offline copy of the pinned official schema")
    parser.add_argument("--kind", choices=("research", "writer", "both"), default="both")
    options = parser.parse_args()
    for kind in ("research", "writer") if options.kind == "both" else (options.kind,):
        asyncio.run(check(options.schema, kind))
