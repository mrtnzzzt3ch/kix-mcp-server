"""Systemanalyse draft adapter with explicit, digest-bound evidence review."""

import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from kix_mcp_server.cmdb_export import export_systemanalyse
from kix_mcp_server.cmdb_files import read_local, write_private_json
from kix_mcp_server.cmdb_intake import IntakeError, main

YAML = b"""schema: 1
ci:
  slug: synthetic
  name: Synthetic computer
  attribute:
    modell: {wert: "PRIVATE", nachweis: "G (Audit)"}
    os: {wert: O, nachweis: O}
beziehungen:
  - {zu: other, richtung: braucht, typ: nutzt}
bewertung: {analyse_stand: 2026-11-29}
"""


def review(raw=YAML):
    proof = dict(kind="G", reference="synthetic:probe", observed_at="2026-11-29T10:00:00Z")
    return dict(
        review_version=1,
        source_sha256=hashlib.sha256(raw).hexdigest(),
        source=dict(
            kind="systemanalyse",
            reference="synthetic:report",
            revision="synthetic-v1",
            observed_at="2026-11-29T10:00:00Z",
            run_status="complete",
        ),
        subject=dict(namespace="example-lab", key="synthetic"),
        field_map=dict(
            name="ci.name", model="ci.attribute.modell", operating_system="ci.attribute.os"
        ),
        evidence=dict(name=proof, model=proof),
    )


def test_export_preserves_unknowns_and_pins_actual_source():
    result, summary = export_systemanalyse(YAML, json.dumps(review()).encode())
    assert result.subject.key == "synthetic"
    assert [f.value for f in result.facts] == ["Synthetic computer", "PRIVATE", None]
    assert result.facts[-1].evidence.kind == "O"
    assert result.source.revision == "sha256:" + hashlib.sha256(YAML).hexdigest()
    assert result.relations == [] and summary["deferred_relation_count"] == 1
    assert "PRIVATE" not in json.dumps(summary)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.update(source_sha256="0" * 64),
        lambda r: r["subject"].update(key="other"),
        lambda r: r["source"].update(kind="audit"),
        lambda r: r["evidence"].pop("model"),
        lambda r: r["evidence"]["model"].update(kind="A"),
        lambda r: r["evidence"].update(operating_system=r["evidence"]["name"]),
        lambda r: r["field_map"].update(model="ci.attribute.missing"),
        lambda r: r["field_map"].update(model="http://outside.invalid"),
        lambda r: r["field_map"].update(model="ci.name"),
        lambda r: r["evidence"].update(fqdn=r["evidence"]["name"]),
    ],
)
def test_invalid_review_is_not_partially_exported(mutate):
    r = review()
    mutate(r)
    with pytest.raises(IntakeError) as error:
        export_systemanalyse(YAML, json.dumps(r).encode())
    assert "PRIVATE" not in str(error.value)


@pytest.mark.parametrize(
    "raw",
    [
        b"schema: true\nci: {slug: synthetic}",
        b"schema: 2\nci: {}",
        b"schema: 1\nci: {}\nci: {}",
        b"schema: 1\nci: &x {slug: synthetic}",
        b"schema: 1\nci: {slug: synthetic, name: *x}",
        b"schema: 1\nci: !!python/object:PRIVATE {}",
        b"schema: 1\nci: !!map {}",
        b"schema: 1\nci: {slug: synthetic}\n---\nfoo: bar",
        b"{[key]: value}",
        b"1: value",
        b"<<: {}",
        b"\xff",
        b"[" * 14 + b"]" * 14,
        b"- x\n" * 2001,
        b" " * (1024 * 1024 + 1),
        b"[",
        b"[]",
        b"schema: 1\nci: {slug: synthetic}\nbeziehungen: wrong",
    ],
)
def test_yaml_and_structure_boundaries(raw):
    with pytest.raises(IntakeError):
        export_systemanalyse(raw, json.dumps(review(raw)).encode())


def test_private_file_creation_and_no_overwrite(tmp_path):
    p = tmp_path / "export.json"
    digest = write_private_json(p, {"synthetic": "PRIVATE"})
    assert digest == hashlib.sha256(p.read_bytes()).hexdigest()
    assert stat.S_IMODE(p.stat().st_mode) == 0o600
    assert read_local(p, (".json",)) == p.read_bytes()
    with pytest.raises(IntakeError):
        write_private_json(p, {})
    parent = tmp_path / "link"
    parent.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(IntakeError):
        write_private_json(parent / "other.json", {})
    assert not (tmp_path / "other.json").exists()


def test_private_file_os_failure_is_redacted(tmp_path, monkeypatch):
    def fail(fd):
        raise OSError("PRIVATE")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(IntakeError) as error:
        write_private_json(tmp_path / "out.json", {})
    assert "PRIVATE" not in str(error.value)


def test_installed_export_cli_is_offline_and_creates_private_manifest(tmp_path):
    source = tmp_path / "source.yml"
    source.write_bytes(YAML)
    reviewfile = tmp_path / "review.json"
    reviewfile.write_text(json.dumps(review()))
    output = tmp_path / "export.json"
    result = subprocess.run(
        [
            str(Path(sys.executable).with_name("kix-cmdb")),
            "export-systemanalyse",
            str(source),
            "--review",
            str(reviewfile),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=5,
        env=os.environ | {"KIX_BASE_URL": "PRIVATE-invalid"},
    )
    assert result.returncode == 0, result.stderr
    assert "PRIVATE" not in result.stdout + result.stderr
    assert (
        json.loads(result.stdout)["manifest_sha256"]
        == hashlib.sha256(output.read_bytes()).hexdigest()
    )
    assert stat.S_IMODE(output.stat().st_mode) == 0o600


def test_export_cli_dispatch_and_digest_failure(tmp_path, capsys):
    source = tmp_path / "source.yml"
    source.write_bytes(YAML)
    reviewfile = tmp_path / "review.json"
    reviewfile.write_text(json.dumps(review()))
    output = tmp_path / "export.json"
    args = [
        "export-systemanalyse",
        str(source),
        "--review",
        str(reviewfile),
        "--output",
        str(output),
    ]
    assert main(args) == 0
    assert (
        json.loads(capsys.readouterr().out)["manifest_sha256"]
        == hashlib.sha256(output.read_bytes()).hexdigest()
    )
    source.write_bytes(YAML + b"\n")
    assert main(args) == 2
    captured = capsys.readouterr()
    assert not captured.out and "PRIVATE" not in captured.err


@pytest.mark.parametrize("value", [b"null", b'""', b'"  "'])
def test_unknown_selected_values_are_not_deletions(value):
    raw = YAML.replace(b'"PRIVATE"', value)
    r = review(raw)
    r["evidence"].pop("model")
    result, _ = export_systemanalyse(raw, json.dumps(r).encode())
    assert result.facts[1].value is None and result.facts[1].evidence.kind == "O"


@pytest.mark.parametrize(
    "raw",
    [
        YAML.replace(b'"PRIVATE"', b"123"),
        YAML.replace(b'"G (Audit)"', b"123"),
        YAML.replace(b'"G (Audit)"', b'"G (Audit)", extra: invalid'),
        b'"<<": {}',
        b"schema: 1\nci: {slug: synthetic}\nbeziehungen:\n" + b"- {}\n" * 101,
    ],
)
def test_unsupported_values_and_relationship_limits(raw):
    with pytest.raises(IntakeError):
        export_systemanalyse(raw, json.dumps(review(raw)).encode())


@pytest.mark.parametrize(
    "raw", [b"PRIVATE", b'{"x":1,"x":2}', b'{"x":NaN}', b" " * (1024 * 1024 + 1)]
)
def test_invalid_review_json_never_exposes_input(raw):
    with pytest.raises(IntakeError) as error:
        export_systemanalyse(YAML, raw)
    assert "PRIVATE" not in str(error.value)


def test_documented_export_chain_and_binding_are_consistent(tmp_path):
    from kix_mcp_server.cmdb_reconcile import parse_model
    from kix_mcp_server.models.cmdb_reconcile import AssetBinding

    root = Path(__file__).resolve().parents[1] / "docs/examples"
    result, _ = export_systemanalyse(
        (root / "systemanalyse-ci.yml").read_bytes(),
        (root / "systemanalyse-review.json").read_bytes(),
    )
    output = tmp_path / "export.json"
    digest = write_private_json(output, result.model_dump(mode="json"))
    assert output.read_bytes() == (root / "systemanalyse-export.json").read_bytes()
    target = parse_model((root / "systemanalyse-binding.json").read_bytes(), AssetBinding)
    assert target.manifest_sha256 == digest and target.subject == result.subject
