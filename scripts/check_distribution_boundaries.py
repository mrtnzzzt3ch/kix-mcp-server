"""CI assertion: the optional example must stay outside both server artifacts."""

import tarfile
import tomllib
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
with zipfile.ZipFile(root / f"dist/kix_mcp_server-{version}-py3-none-any.whl") as wheel:
    names = wheel.namelist()
    assert not any(
        "kix_systemanalyse_adapter" in name or name.startswith("examples/") for name in names
    )
    metadata = wheel.read(f"kix_mcp_server-{version}.dist-info/METADATA").decode()
    assert "requires-dist: pyyaml" not in metadata.lower()
with tarfile.open(root / f"dist/kix_mcp_server-{version}.tar.gz") as archive:
    assert not any(
        name.split("/")[1:2] == ["examples"] or "kix_systemanalyse_adapter" in name
        for name in archive.getnames()
    )
adapter_version = tomllib.loads(
    (root / "examples/systemanalyse-adapter/pyproject.toml").read_text()
)["project"]["version"]
with zipfile.ZipFile(
    root / f"dist/kix_systemanalyse_adapter-{adapter_version}-py3-none-any.whl"
) as wheel:
    assert "kix_systemanalyse_adapter/adapter.py" in wheel.namelist()
print("Core wheel/sdist exclude example; separate adapter wheel exists.")
