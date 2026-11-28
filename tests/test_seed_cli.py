"""CLI boundaries and integration with mock-only writer/journal."""

import json
import subprocess
import sys

import pytest
from test_seed_journal import Writer
from test_seed_plan import ARGS

from kix_mcp_server.seed.cli import main
from kix_mcp_server.seed.plan import build_plan, plan_digest


def plan_args(path):
    args = ["plan", "--output", str(path)]
    for key, value in ARGS.items():
        args += ["--" + key.replace("_", "-"), str(value)]
    return args


def test_offline_cli_plan_and_no_overwrite(tmp_path, capsys):
    output = tmp_path / "private" / "plan.json"
    assert main(plan_args(output)) == 0
    assert output.stat().st_mode & 0o777 == 0o600
    assert "sha256" in capsys.readouterr().out
    original = output.read_bytes()
    assert main(plan_args(output)) == 1
    assert output.read_bytes() == original


def test_real_subprocess_offline_plan(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "kix_mcp_server.seed.cli",
            *plan_args(tmp_path / "data" / "plan.json"),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0 and "sha256" in result.stdout


def test_help_has_no_write_side_effects():
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


@pytest.fixture
def apply_files(tmp_path, request):
    plan = build_plan(**ARGS, count=getattr(request, "param", 3))
    source = tmp_path / "plan.json"
    source.write_text(plan.model_dump_json())
    source.chmod(0o600)
    review = tmp_path / "review.json"
    review.write_text(
        json.dumps(
            dict(
                plan_digest=plan_digest(plan),
                target_url=ARGS["target_url"],
                writer_login=ARGS["writer_login"],
                mail_isolation_evidence=(
                    "Synthetic: outbound SMTP disabled by isolated test network."
                ),
                automation_evidence="Synthetic: reviewed test configuration, no external jobs.",
                identity_mapping_evidence="Synthetic: IDs, internal channel and sender checked.",
            )
        )
    )
    review.chmod(0o600)
    args = [
        "apply",
        "--plan",
        str(source),
        "--target-url",
        ARGS["target_url"],
        "--approve-sha256",
        plan_digest(plan),
        "--safety-review",
        str(review),
        "--journal-dir",
        str(tmp_path / "journal"),
    ]
    return args, source, review


@pytest.mark.parametrize(
    "flag,value", [("--approve-sha256", "0" * 64), ("--target-url", "https://other.invalid/api/v1")]
)
def test_wrong_binding_is_rejected_before_configuration(apply_files, flag, value):
    args, _, _ = apply_files
    args[args.index(flag) + 1] = value
    assert main(args) == 2


def test_missing_configuration_is_redacted(apply_files, capsys):
    args, _, _ = apply_files
    assert main(args) == 2
    assert "input_value" not in capsys.readouterr().err


def test_wrong_or_symlink_review_is_rejected(apply_files, tmp_path):
    args, _, review = apply_files
    review.write_text('{"password":"synthetic-secret"}')
    assert main(args) == 2
    review.unlink()
    review.symlink_to(tmp_path / "missing")
    assert main(args) == 2


def test_full_apply_uses_only_seed_configuration(apply_files, monkeypatch):
    args, _, _ = apply_files
    from kix_mcp_server.seed import cli

    writer = Writer()

    class Context:
        async def __aenter__(self):
            return writer

        async def __aexit__(self, *args):
            pass

    monkeypatch.setenv("KIX_SEED_BASE_URL", ARGS["target_url"])
    monkeypatch.setenv("KIX_SEED_USERNAME", ARGS["writer_login"])
    monkeypatch.setenv("KIX_SEED_PASSWORD", "synthetic-secret")
    monkeypatch.setattr(cli, "SeedWriter", lambda settings: Context())
    assert main(args) == 0
    assert writer.created == [1, 2, 3]


def test_unknown_arguments_fail():
    with pytest.raises(SystemExit) as exc:
        main(["apply", "--password", "forbidden"])
    assert exc.value.code == 2


def test_argument_errors_never_echo_values(capsys, apply_files):
    with pytest.raises(SystemExit):
        main(apply_files[0] + ["--password", "synthetic-secret-argument"])
    assert "synthetic-secret-argument" not in capsys.readouterr().err


def test_journal_rejection_happens_before_login(apply_files, monkeypatch, tmp_path):
    args, _, _ = apply_files
    from kix_mcp_server.seed import cli

    for key, value in {
        "BASE_URL": ARGS["target_url"],
        "USERNAME": ARGS["writer_login"],
        "PASSWORD": "synthetic",
    }.items():
        monkeypatch.setenv("KIX_SEED_" + key, value)
    journal_dir = tmp_path / "journal"
    journal_dir.symlink_to(tmp_path, target_is_directory=True)
    entered = []

    class Context:
        async def __aenter__(self):
            entered.append(True)
            return Writer()

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(cli, "SeedWriter", lambda settings: Context())
    assert main(args) != 0
    assert entered == []


@pytest.mark.parametrize("kind", ["review", "writer"])
def test_review_and_writer_bindings_are_checked(apply_files, monkeypatch, kind):
    args, _, review = apply_files
    if kind == "review":
        data = json.loads(review.read_text())
        data["plan_digest"] = "0" * 64
        review.write_text(json.dumps(data))
    else:
        monkeypatch.setenv("KIX_SEED_BASE_URL", ARGS["target_url"])
        monkeypatch.setenv("KIX_SEED_USERNAME", "other")
        monkeypatch.setenv("KIX_SEED_PASSWORD", "synthetic")
    assert main(args) == 2


def test_cli_api_failure_returns_one(apply_files, monkeypatch, capsys):
    from kix_mcp_server.api.errors import KixError
    from kix_mcp_server.seed import cli

    for key, value in {
        "BASE_URL": ARGS["target_url"],
        "USERNAME": ARGS["writer_login"],
        "PASSWORD": "synthetic",
    }.items():
        monkeypatch.setenv("KIX_SEED_" + key, value)

    class Failing:
        async def __aenter__(self):
            raise KixError("KIX authentication failed or permission was denied.")

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(cli, "SeedWriter", lambda settings: Failing())
    assert main(apply_files[0]) == 1
    assert "permission" in capsys.readouterr().out


def test_module_entrypoint_runs_without_network(monkeypatch):
    import runpy

    from kix_mcp_server.seed import cli

    monkeypatch.setattr(cli, "main", lambda: 0)
    # Run as main using help so argparse exits before configuration/network access.
    monkeypatch.setattr(sys, "argv", ["kix-seed", "--help"])
    with pytest.warns(RuntimeWarning), pytest.raises(SystemExit) as exc:
        runpy.run_module("kix_mcp_server.seed.cli", run_name="__main__")
    assert exc.value.code == 0


@pytest.mark.parametrize("apply_files", [3, 20], indirect=True)
def test_full_cli_with_real_writer_and_mock_http(apply_files, monkeypatch):
    import httpx

    from kix_mcp_server.api.seed import SeedWriter
    from kix_mcp_server.seed import cli

    created = {}
    methods = []

    def handler(request):
        methods.append(request.method)
        endpoint = request.url.path
        if endpoint.endswith("/auth"):
            return httpx.Response(201, json={"Token": "synthetic"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.method == "POST":
            payload = json.loads(request.content)["Ticket"]
            ticket_id = 100 + len(created)
            created[ticket_id] = payload
            return httpx.Response(201, json={"TicketID": ticket_id})
        if endpoint.endswith("/tickets"):
            marker = json.loads(request.url.params["search"])["Ticket"]["OR"][0]["Value"]
            assert not any(marker in payload["Title"] for payload in created.values())
            return httpx.Response(200, json={"Ticket": []})
        ticket_id = int(endpoint.split("/tickets/")[1].split("/")[0])
        payload = created[ticket_id]
        if endpoint.endswith("/articles"):
            article = payload["Articles"][0] | {"ArticleID": ticket_id, "TicketID": ticket_id}
            return httpx.Response(200, json={"Article": [article]})
        return httpx.Response(
            200,
            json={
                "Ticket": payload
                | {
                    "TicketID": ticket_id,
                    "TicketNumber": f"SYN-{ticket_id}",
                }
            },
        )

    for key, value in {
        "BASE_URL": ARGS["target_url"],
        "USERNAME": ARGS["writer_login"],
        "PASSWORD": "synthetic",
    }.items():
        monkeypatch.setenv("KIX_SEED_" + key, value)
    monkeypatch.setattr(
        cli,
        "SeedWriter",
        lambda settings: SeedWriter(settings, transport=httpx.MockTransport(handler)),
    )
    assert main(apply_files[0]) == 0
    assert main(apply_files[0]) == 0
    count = len(json.loads(apply_files[1].read_text())["items"])
    assert len(created) == count
    assert methods.count("POST") == count + 2 and methods.count("DELETE") == 2
