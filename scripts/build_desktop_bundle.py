"""Build an allowlisted MCPB from the current wheel and locked runtime versions."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(kind, offline):
    """Build one package; all inputs are explicit allowlisted repository artifacts."""
    options = argparse.Namespace(offline=offline)

    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    version = project["version"]
    wheel = ROOT / "dist" / f"kix_mcp_server-{version}-py3-none-any.whl"
    if not wheel.is_file():
        raise SystemExit("Build the current core wheel with uv build first.")
    manifest = json.loads(
        (
            ROOT / ("desktop/writer-manifest.json" if kind == "writer" else "desktop/manifest.json")
        ).read_text()
    )
    if manifest["version"] != version:
        raise SystemExit("Manifest and project versions differ.")
    packages = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    pins = sorted(f"{p['name']}=={p['version']}" for p in packages if "registry" in p["source"])
    uv = os.environ.get("KIX_BUILD_UV") or shutil.which("uv")
    if not uv:
        raise SystemExit("uv is required to build the Desktop bundle.")
    with tempfile.TemporaryDirectory(prefix="kix-mcpb-") as temporary:
        stage = Path(temporary)
        (stage / "wheels").mkdir()
        shutil.copyfile(wheel, stage / "wheels" / wheel.name)
        runtime = (
            '[project]\nname = "kix-desktop-runtime"\nversion = "' + version + '"\n'
            'requires-python = ">=3.13,<3.14"\n'
            'dependencies = ["kix-mcp-server==' + version + '"]\n\n'
            '[tool.uv.sources]\nkix-mcp-server = { path = "wheels/' + wheel.name + '" }\n\n'
            "[tool.uv]\nconstraint-dependencies = " + json.dumps(pins) + "\n"
        )
        (stage / "pyproject.toml").write_text(runtime)
        subprocess.run(
            [uv, "lock", *(["--offline"] if options.offline else []), "--directory", str(stage)],
            check=True,
        )
        (stage / "server").mkdir()
        module = "desktop_writer" if kind == "writer" else "desktop_combined"
        (stage / "server/main.py").write_text(
            f"from kix_mcp_server.{module} import main\n\nmain()\n"
        )
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        output = ROOT / "dist" / f"{manifest['name']}-{version}.mcpb"
        members = [
            "manifest.json",
            "pyproject.toml",
            "uv.lock",
            "server/main.py",
            "wheels/" + wheel.name,
        ]
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name in members:
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, (stage / name).read_bytes())
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        output.with_suffix(".mcpb.sha256").write_text(f"{digest}  {output.name}\n")
        print(f"Built {output.name}: {output.stat().st_size} bytes; SHA256 {digest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use cached registry metadata only")
    parser.add_argument(
        "--kind", choices=("combined", "research", "writer", "both"), default="combined"
    )
    options = parser.parse_args()
    for kind in ("research", "writer") if options.kind == "both" else (options.kind,):
        build(kind, options.offline)


if __name__ == "__main__":
    main()
