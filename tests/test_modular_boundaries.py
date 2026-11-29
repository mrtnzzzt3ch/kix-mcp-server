"""Pin neutral dependency boundaries without weakening existing behavior tests."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "src/kix_mcp_server"


def imports(path):
    return [
        node.module
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.ImportFrom) and node.module
    ]


def test_general_models_and_writers_do_not_depend_on_seed():
    for folder in ("writes", "models"):
        for path in (ROOT / folder).glob("*.py"):
            if path.name == "seed.py":
                continue
            assert not any(
                name.startswith(("kix_mcp_server.seed", "kix_mcp_server.models.seed"))
                for name in imports(path)
            ), path


def test_seed_reexports_keep_model_and_private_file_contracts(tmp_path):
    from kix_mcp_server import local_files
    from kix_mcp_server.models.base import StrictModel
    from kix_mcp_server.models.seed import SeedModel
    from kix_mcp_server.seed import journal

    assert SeedModel is StrictModel
    for name in ("read_private", "reject_symlinks", "secure_directory", "save_journal"):
        assert getattr(journal, name) is getattr(local_files, name)
    path = tmp_path / "private.json"
    model = StrictModel()
    local_files.save_journal(path, model)
    assert path.stat().st_mode & 0o777 == 0o600
    assert journal.read_private(path) == b"{}"


@pytest.mark.parametrize(
    "domain", ["assets", "contacts", "faq", "faq_categories", "connection", "links", "attachments"]
)
def test_independent_clients_have_no_ticket_dependency(domain):
    import importlib

    from kix_mcp_server.api.session import SessionClient

    module = importlib.import_module("kix_mcp_server.api." + domain)
    assert "kix_mcp_server.api.client" not in imports(ROOT / "api" / (domain + ".py"))
    client = next(
        cls
        for name, cls in vars(module).items()
        if name.endswith("Client") and name != "SessionClient"
    )
    assert issubclass(client, SessionClient)
    assert not hasattr(client, "list_tickets")


def test_general_tools_do_not_load_configuration_from_tickets():
    for path in (ROOT / "tools").glob("*.py"):
        if path.name == "tickets.py":
            continue
        assert "kix_mcp_server.tools.tickets" not in imports(path), path


def test_server_composition_does_not_import_seed_runtime():
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from kix_mcp_server.server import create_server; "
            "create_server(); "
            "assert not any(n.startswith('kix_mcp_server.seed') "
            "or n == 'kix_mcp_server.models.seed' for n in sys.modules)",
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
