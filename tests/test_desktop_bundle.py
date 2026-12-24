"""The installer declares only research configuration and the UV runtime."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_configuration_and_launch_contract():
    manifest = json.loads((ROOT / "desktop/manifest.json").read_text())
    assert manifest["manifest_version"] == "0.4"
    assert manifest["server"]["type"] == "uv"
    assert manifest["compatibility"]["platforms"] == ["darwin"]
    assert manifest["license"] == "Apache-2.0"
    config = manifest["server"]["mcp_config"]
    assert config["command"] == "uv"
    assert "--locked" in config["args"] and "--no-dev" in config["args"]
    assert manifest["display_name"] == "KIX"
    assert set(config["env"]) == {"KIX_PACKAGE_" + key.upper() for key in manifest["user_config"]}
    assert manifest["user_config"]["password"]["sensitive"] is True
    assert manifest["user_config"]["writer_password"]["sensitive"] is True
    assert manifest["user_config"]["write_enabled"]["default"] is False
    assert {k for k, v in manifest["user_config"].items() if v["required"]} == {
        "context",
        "base_url",
        "username",
        "password",
    }
    for name in (
        "create_ticket",
        "add_note",
        "set_state",
        "set_fields",
        "create_asset",
        "update_asset",
        "create_link",
        "remove_link",
    ):
        assert manifest["user_config"][name]["type"] == "boolean"
        assert manifest["user_config"][name]["default"] is False


def test_schema_pin_matches_the_official_commit_original_bytes():
    # Independently downloaded original blob: 7920 bytes, no final newline.
    # Text-tool reserialization added one newline and produced the wrong pin in 0.27.0.
    import runpy

    script = runpy.run_path(str(ROOT / "scripts/check_desktop_bundle.py"))
    assert script["SCHEMA_SHA256"] == (
        "068557824c651d6d49b86ad132adeafe62ca788d918b3e1e2b224bf0f91320fd"
    )
    assert "70fe3b34cd6dff1b3bba046638edc72a6467a4fb" in script["SCHEMA_URL"]


def test_writer_manifest_is_separate_and_has_no_approval_rpc():
    manifest = json.loads((ROOT / "desktop/writer-manifest.json").read_text())
    assert manifest["name"] == "kix-mcp-writer"
    assert manifest["display_name"] == "KIX Änderungen"
    assert manifest["license"] == "Apache-2.0"
    assert set(manifest["user_config"]) == {"context", "password", "profile"}
    assert manifest["user_config"]["password"]["sensitive"]
    assert manifest["user_config"]["profile"]["type"] == "file"
    assert set(manifest["server"]["mcp_config"]["env"]) == {
        "KIX_WORKBENCH_CONTEXT",
        "KIX_WORKBENCH_PASSWORD",
        "KIX_WORKBENCH_PROFILE",
    }
