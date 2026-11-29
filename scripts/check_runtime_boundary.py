"""Run with the separately installed core wheel, without the optional example."""

import os
import subprocess
import sys
import tempfile
from importlib.metadata import distribution
from importlib.util import find_spec
from pathlib import Path

from kix_mcp_server.cmdb_export import export_systemanalyse
from kix_mcp_server.cmdb_intake import IntakeError
from kix_mcp_server.cmdb_prepare import prepare_from_manifest  # noqa: F401
from kix_mcp_server.server import create_server

assert find_spec("kix_systemanalyse_adapter") is None
create_server()

try:
    export_systemanalyse(b"", b"")
except IntakeError as error:
    assert "kix-systemanalyse-adapter" in str(error)
else:
    raise AssertionError("Export requires the separately installed example")
assert not any(r.lower().startswith("pyyaml") for r in distribution("kix-mcp-server").requires)
print("Core wheel runs without optional example; legacy export fails safely.")


# Fresh child: selecting a private research context needs no reader file or adapter.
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
