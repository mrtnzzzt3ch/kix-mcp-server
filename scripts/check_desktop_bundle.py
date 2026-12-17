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
            assert manifest["license"] == "Apache-2.0"
            lock = tomllib.loads(archive.read("uv.lock").decode())
            assert not any(p["name"] == "kix-systemanalyse-adapter" for p in lock["package"])
            assert not any(p["name"] in ("pytest", "ruff", "pytest-cov") for p in lock["package"])
            with zipfile.ZipFile(io.BytesIO(archive.read("wheels/" + wheel_name))) as wheel:
                assert (
                    wheel.read(f"kix_mcp_server-{version}.dist-info/licenses/LICENSE")
                    == (ROOT / "LICENSE").read_bytes()
                )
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
        home = stage / "synthetic-home"
        home.mkdir(mode=0o700)
        environment.update(HOME=str(home), UV_PYTHON=str(stage / ".venv/bin/python"))
        if kind == "writer":
            environment.update(
                KIX_WORKBENCH_CONTEXT="bundle-smoke",
                KIX_WORKBENCH_PASSWORD="synthetic-only-not-a-real-secret",
            )
        else:
            environment.update(
                {
                    "KIX_PACKAGE_" + key.upper(): str(field.get("default", "")).lower()
                    if field["type"] == "boolean"
                    else str(field.get("default", ""))
                    for key, field in manifest["user_config"].items()
                }
            )
            environment.update(
                KIX_PACKAGE_CONTEXT="bundle-smoke",
                KIX_PACKAGE_BASE_URL="https://synthetic.example.invalid/api/v1",
                KIX_PACKAGE_USERNAME="synthetic-reader",
                KIX_PACKAGE_PASSWORD="synthetic-only-not-a-real-secret",
            )
        config = manifest["server"]["mcp_config"]
        args = [arg.replace("${__dirname}", str(stage)) for arg in config["args"]]
        # Invalid .env must not break local diagnostics or feed the Desktop reader.
        (stage / ".env").write_text("KIX_MCP_MODULES=not-json\nKIX_PASSWORD=wrong\n")
        transport = StdioTransport(command=uv, args=args, env=environment, keep_alive=False)
        async with Client(transport, timeout=30) as client:
            names = {tool.name for tool in await client.list_tools()}
            assert len(names) == (13 if kind == "writer" else 44)
            if kind == "writer":
                assert "server_info" not in names and not any("approve" in n for n in names)
                info = (await client.call_tool("kix_writer_info", {})).structured_content
                assert info["profile"] == "missing"
                helper = Path(info["helper_path"])
            else:
                info = (await client.call_tool("server_info", {})).structured_content
                assert info["context"]["context_id"] == "bundle-smoke"
                assert info["context"]["business_writes"] == "blocked"
            assert info["version"] == version and info["transport"] == "stdio"
            assert info["kix_connection"] == "not_checked"
        if kind != "writer":
            profile = stage / "synthetic-cmdb.json"
            profile.touch(mode=0o600)
            profile.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "base_url": environment["KIX_PACKAGE_BASE_URL"],
                        "classes": {"4": {"fields": {"Model": {"read": True, "write": True}}}},
                        "deployment_state_ids": [1],
                        "incident_state_ids": [2],
                    }
                )
            )
            environment.update(
                KIX_PACKAGE_CMDB_PROFILE=str(profile),
                KIX_PACKAGE_CREATE_ASSET="true",
                KIX_PACKAGE_WRITE_ENABLED="true",
                KIX_PACKAGE_ADD_NOTE="true",
                KIX_PACKAGE_WRITER_CONTEXT="bundle-writer",
                KIX_PACKAGE_WRITER_USERNAME="synthetic-writer",
                KIX_PACKAGE_WRITER_PASSWORD="synthetic-writer-secret",
                KIX_PACKAGE_NOTE_CHANNEL_ID="1",
                KIX_PACKAGE_AGENT_SENDER_TYPE_ID="1",
                KIX_PACKAGE_QUEUE_IDS="1",
                KIX_PACKAGE_STATE_IDS="2",
                KIX_PACKAGE_PRIORITY_IDS="3",
                KIX_PACKAGE_TYPE_IDS="1",
            )
            async with Client(
                StdioTransport(command=uv, args=args, env=environment, keep_alive=False), timeout=30
            ) as client:
                info = (await client.call_tool("kix_writer_info", {})).structured_content
                assert (
                    info["enabled_operations"] == ["add_note", "create_asset"]
                    and not info["configuration_errors"]
                )
                helper = Path(info["helper_path"])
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
            assert "synthetic-writer-secret" not in helper.read_text()
            master, slave = pty.openpty()
            process = subprocess.Popen(
                [str(helper)], stdin=slave, stdout=slave, stderr=slave, env=environment
            )
            os.close(slave)
            try:
                os.write(master, b"1\n1\n1\n")  # Typos are retried, then refused.
                assert (
                    process.wait(timeout=30) == 2
                )  # Dialog-managed helper cannot reconfigure policy.
            finally:
                os.close(master)
                if process.poll() is None:
                    process.kill()
                    process.wait()
            assert not (
                home
                / "Library/Application Support/kix-mcp-server/workbench/profiles/bundle-writer.json"
            ).exists()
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
    parser.add_argument(
        "--kind", choices=("combined", "research", "writer", "both"), default="combined"
    )
    options = parser.parse_args()
    for kind in ("research", "writer") if options.kind == "both" else (options.kind,):
        asyncio.run(check(options.schema, kind))
