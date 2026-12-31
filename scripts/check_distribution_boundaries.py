"""CI assertion: license and dependency metadata of both server artifacts."""

import tarfile
import tomllib
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
with zipfile.ZipFile(root / f"dist/kix_mcp_server-{version}-py3-none-any.whl") as wheel:
    metadata = wheel.read(f"kix_mcp_server-{version}.dist-info/METADATA").decode()
    assert "requires-dist: pyyaml" not in metadata.lower()
    assert "License-Expression: Apache-2.0" in metadata
    assert (
        wheel.read(f"kix_mcp_server-{version}.dist-info/licenses/LICENSE")
        == (root / "LICENSE").read_bytes()
    )
with tarfile.open(root / f"dist/kix_mcp_server-{version}.tar.gz") as archive:
    license_member = archive.extractfile(f"kix_mcp_server-{version}/LICENSE")
    assert license_member is not None
    assert license_member.read() == (root / "LICENSE").read_bytes()
print("Wheel and sdist carry the license and no direct YAML dependency.")
