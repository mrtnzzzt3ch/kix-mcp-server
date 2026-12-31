"""Run with the separately installed core wheel, without development packages."""

import os
import subprocess
import sys
import tempfile
from importlib.metadata import distribution
from pathlib import Path

from kix_mcp_server.server import create_server

create_server()
assert not any(r.lower().startswith("pyyaml") for r in distribution("kix-mcp-server").requires)
print("Core wheel starts from a runtime-only installation.")


# Fresh child: selecting a private research context needs no reader file.
with tempfile.TemporaryDirectory(prefix="kix-context-") as temporary:
    context = Path(temporary).resolve() / "synthetic-context"
    context.mkdir(mode=0o700)
    code = (
        "from kix_mcp_server.server import create_server; "
        "from kix_mcp_server.tools.diagnostics import server_info; "
        "create_server(modules=()); "
        "details=server_info().model_dump(mode='json'); "
        "assert details['context']['context_id'] == 'synthetic-context'"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        env=dict(os.environ, KIX_MCP_CONTEXT_DIR=str(context)),
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
print("Installed core wheel supports research diagnostics without reader credentials.")
