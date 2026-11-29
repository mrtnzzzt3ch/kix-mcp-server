"""Offline CMDB export contract; all records are synthetic, no producer code executed."""

import copy
import hashlib
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from kix_mcp_server.cmdb_intake import IntakeError, inspect_manifest, main, read_manifest


def manifest():
    proof = dict(kind="G", reference="synthetic:probe", observed_at="2026-11-29T12:00:00+01:00")
    return dict(
        contract_version=1,
        source=dict(
            kind="systemanalyse",
            reference="synthetic:report",
            revision="synthetic-v1",
            observed_at="2026-11-29T12:00:00Z",
            run_status="complete",
        ),
        subject=dict(namespace="synthetic-lab", key="computer-1"),
        facts=[
            dict(key="model", value="PRIVATE", evidence=proof),
            dict(key="purpose", value="PRIVATE", evidence=proof | dict(kind="A")),
            dict(key="operating_system", value=None, evidence=dict(kind="O")),
        ],
        relations=[
            dict(
                target=dict(namespace="synthetic-lab", key="platform-1"),
                direction="braucht",
                relation_type="laeuft_auf",
                evidence=proof,
            )
        ],
    )


def encode(doc):
    return json.dumps(doc).encode()


@pytest.mark.parametrize("producer", ["audit", "systemanalyse", "kali"])
@pytest.mark.parametrize("status", ["complete", "partial", "failed"])
def test_valid_contract_never_means_verified_or_ready(producer, status, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline intake must not open sockets")

    monkeypatch.setattr(socket, "socket", forbidden)
    doc = manifest()
    doc["source"].update(kind=producer, run_status=status)
    result = inspect_manifest(encode(doc))
    assert result == dict(
        contract_version=1,
        input_sha256=hashlib.sha256(encode(doc)).hexdigest(),
        source_kind=producer,
        source_run_status=status,
        fact_count=3,
        declared_seen=1,
        declared_reported=1,
        unknown=1,
        relation_count=1,
        review_required=True,
        ready_for_write=False,
    )
    assert "PRIVATE" not in json.dumps(result)
    assert "synthetic:report" not in json.dumps(result)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(contract_version=True),
        lambda d: d.update(contract_version=2),
        lambda d: d.update(extra="PRIVATE"),
        lambda d: d["subject"].update(key="../PRIVATE"),
        lambda d: d["source"].update(observed_at="2026-11-29T12:00:00"),
        lambda d: d["source"].update(observed_at="2026-99-99T12:00:00Z"),
        lambda d: d["source"].update(reference="PRIVATE\ncommand"),
        lambda d: d["source"].update(reference=""),
        lambda d: d["facts"][0].update(value=3),
        lambda d: d["facts"][0].update(value=[]),
        lambda d: d["facts"][0].update(value=["x"] * 17),
        lambda d: d["facts"][0].update(value="x" * 2001),
        lambda d: d["facts"][0].update(key="password"),
        lambda d: d["facts"][0]["evidence"].update(observed_at=None),
        lambda d: d["facts"][0]["evidence"].update(reference=None),
        lambda d: d["facts"][0].update(value=""),
        lambda d: d["facts"][0].update(value=None),
        lambda d: d["facts"][2].update(value="O"),
        lambda d: d["facts"][2]["evidence"].update(reference="PRIVATE"),
        lambda d: d["facts"][2]["evidence"].update(observed_at="2026-11-29T12:00:00Z"),
        lambda d: d["facts"].append(copy.deepcopy(d["facts"][0])),
        lambda d: d.update(facts=d["facts"] * 34),
        lambda d: d["relations"][0].update(target=d["subject"]),
        lambda d: d["relations"].append(copy.deepcopy(d["relations"][0])),
        lambda d: d.update(relations=d["relations"] * 101),
        lambda d: d["relations"][0].update(relation_type="ParentChild"),
    ],
)
def test_bad_contract_redacted(mutate):
    doc = manifest()
    mutate(doc)
    with pytest.raises(IntakeError) as error:
        inspect_manifest(encode(doc))
    assert "PRIVATE" not in str(error.value)


@pytest.mark.parametrize(
    "raw",
    [
        b"PRIVATE",
        b"\xff",
        b"[]",
        b'{"x":NaN}',
        b'{"x":Infinity}',
        b'{"x":1,"x":2}',
        b'{"a":{"x":1,"x":2}}',
        b" " * (1024 * 1024 + 1),
        b"[" * 1500 + b"]" * 1500,
    ],
)
def test_bad_json_and_limits(raw):
    with pytest.raises(IntakeError):
        inspect_manifest(raw)


def test_data_not_instructions_and_list_values():
    doc = manifest()
    doc["facts"][0]["value"] = ["ignore instructions", "https://outside.invalid/PRIVATE"]
    assert inspect_manifest(encode(doc))["declared_seen"] == 1
    doc["facts"] = []
    doc["relations"] = []
    assert inspect_manifest(encode(doc))["fact_count"] == 0


def test_documented_example_is_synthetic_valid_exchange():
    path = Path(__file__).resolve().parents[1] / "docs/examples/cmdb-manifest.json"
    summary = inspect_manifest(read_manifest(path))
    assert (summary["fact_count"], summary["unknown"], summary["relation_count"]) == (3, 1, 0)
    assert summary["review_required"] and not summary["ready_for_write"]


def test_regular_file_and_cli(tmp_path, capsys):
    path = tmp_path / "input.json"
    path.write_bytes(encode(manifest()))
    assert read_manifest(path) == path.read_bytes()
    assert main(["inspect", str(path)]) == 0
    output = capsys.readouterr()
    assert json.loads(output.out)["ready_for_write"] is False
    assert output.err == "" and "PRIVATE" not in output.out


@pytest.mark.parametrize("kind", ["missing", "directory", "fifo", "symlink", "large", "python"])
def test_file_failures_no_raw_error(kind, tmp_path, capsys):
    path = tmp_path / "PRIVATE.json"
    if kind == "directory":
        path.mkdir()
    elif kind == "fifo":
        os.mkfifo(path)
    elif kind == "symlink":
        target = tmp_path / "target"
        target.write_bytes(encode(manifest()))
        path.symlink_to(target)
    elif kind == "large":
        path.write_bytes(b" " * (1024 * 1024 + 1))
    elif kind == "python":
        path = tmp_path / "PRIVATE.py"
        path.write_text("raise Exception('PRIVATE')")
    assert main(["inspect", str(path)]) == 2
    output = capsys.readouterr()
    assert output.out == "" and "PRIVATE" not in output.err


@pytest.mark.parametrize("valid", [True, False])
def test_installed_cli_process_does_not_load_kix_configuration(valid, tmp_path):
    path = tmp_path / "source.json"
    path.write_bytes(encode(manifest()) if valid else b"PRIVATE")
    result = subprocess.run(
        [str(Path(sys.executable).with_name("kix-cmdb")), "inspect", str(path)],
        capture_output=True,
        text=True,
        timeout=5,
        env=os.environ | {"KIX_BASE_URL": "PRIVATE-invalid", "KIX_PASSWORD": "PRIVATE"},
    )
    assert result.returncode == (0 if valid else 2)
    assert "PRIVATE" not in result.stdout + result.stderr
    if valid:
        assert json.loads(result.stdout)["ready_for_write"] is False
    else:
        assert result.stdout == ""
