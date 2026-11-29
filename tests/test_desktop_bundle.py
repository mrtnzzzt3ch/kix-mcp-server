"""The installer declares only research configuration and the UV runtime."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_configuration_and_launch_contract():
    manifest = json.loads((ROOT / "desktop/manifest.json").read_text())
    assert manifest["manifest_version"] == "0.4"
    assert manifest["server"]["type"] == "uv"
    assert manifest["compatibility"]["platforms"] == ["darwin"]
    assert "license" not in manifest
    config = manifest["server"]["mcp_config"]
    assert config["command"] == "uv"
    assert "--locked" in config["args"] and "--no-dev" in config["args"]
    assert set(config["env"]) == {
        "KIX_DESKTOP_CONTEXT",
        "KIX_DESKTOP_BASE_URL",
        "KIX_DESKTOP_USERNAME",
        "KIX_DESKTOP_PASSWORD",
    }
    assert manifest["user_config"]["password"]["sensitive"] is True
    assert set(manifest["user_config"]) == {"context", "base_url", "username", "password"}
    assert all(v["required"] for v in manifest["user_config"].values())
