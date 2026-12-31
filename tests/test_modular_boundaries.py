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


def test_failed_private_save_leaves_no_file(tmp_path):
    from kix_mcp_server.local_files import save_journal
    from kix_mcp_server.models.base import StrictModel

    with pytest.raises(OSError):
        save_journal(tmp_path / "missing" / "plan.json", StrictModel())
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("module", ["cli", "asset_cli", "link_cli"])
def test_operator_commands_never_echo_bad_arguments(module, capsys):
    import importlib

    main = importlib.import_module("kix_mcp_server.writes." + module).main
    with pytest.raises(SystemExit) as error:
        main(["--password", "PRIVATE-value"])
    captured = capsys.readouterr()
    assert error.value.code == 2 and "Invalid arguments" in captured.err
    assert "PRIVATE" not in captured.out + captured.err
