"""Run with the separately installed core wheel, without the optional example."""

from importlib.metadata import distribution
from importlib.util import find_spec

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
