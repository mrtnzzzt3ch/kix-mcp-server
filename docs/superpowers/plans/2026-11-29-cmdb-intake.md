# Offline CMDB Intake Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Ein lokaler Import-Check prüft deklarierte Nachweise ohne KIX-/Netzzugriff.

**Architecture:** Strikte Pydantic-Eingangsmodelle, begrenzter JSON-Dateileser, separate CLI.
Keine Erweiterung der MCP-Registry oder der Geschäfts-Schreibpfade.

**Tech Stack:** Python 3.13, bestehendes Pydantic/uv, pytest, Ruff; keine neue Abhängigkeit.

**Spec:** [2026-11-29-cmdb-intake-design.md](../specs/2026-11-29-cmdb-intake-design.md)

## Global Constraints

- Ausschließlich vorhandenes Repository; keine Skills aus dem Archiv ausführen/installieren.
- KIX ist CMDB; GitLab ist Nachweisablage, kein zweiter Stammdaten-Master.
- Input <=1 MiB, maximal 100 Facts/100 Relations, Texte <=2000, Listen 1–16.
- Keine Netzwerk-, Auth-, Shell- oder Geschäfts-Schreiboperationen, keine neuen Abhängigkeiten.
- G/A deklarieren Herkunft, keine unabhängige Wahrheit; O=null ist keine Löschanweisung.
- STDOUT nur Spec-Summary; keine Quellenwerte/-pfade oder Validierungsdetails.

## Review Focus

1. Bool als Vertragsversion/IDs oder Zahlen statt Text dürfen nicht still konvertieren.
2. Teil-/Fehlerlauf mit Ausgabe darf nie als vollständig oder schreibfertig gelten.
3. Fehlende Zeit/Quelle in G/A darf nicht aus anderen Datumsfeldern geraten werden.
4. JSON-Duplikate/NaN, Symlink/FIFO und Größenüberschreitung müssen ohne Rohfehler abbrechen.
5. Eingebettete Anweisungen/URLs dürfen weder Ausführung noch externe Abfragen bewirken.

## Task 1: Strikter Vertrag und lokale Summary

**Files:** Create models/cmdb_intake.py und cmdb_intake.py unter src/kix_mcp_server/;
Create tests/test_cmdb_intake.py.

**Interfaces:** `inspect_manifest(raw: bytes) -> dict` prüft JSON/Modelle und liefert exakt
die Spec-Summary. `IntakeError` enthält ausschließlich kontrollierte Meldungen.

- [x] Synthetische Tests zuerst: alle Producer und Laufstatus; G/A/O-Zählung; private Marker
  fehlen in Summary; falsche Typen, Quellenzeiten, Duplikate, Selbstkanten, Grenzen scheitern.
- [x] `uv run --frozen pytest tests/test_cmdb_intake.py` rot bestätigen.
- [x] Strikte Modelle und `inspect_manifest` implementieren, keine impliziten Herkunftsannahmen.
- [x] Gezielte Tests grün; alle fünf Review-Fokusklassen abdecken.

## Task 2: Dateigrenze und CLI

**Files:** Modify cmdb_intake.py, pyproject.toml, uv.lock, tests/test_cmdb_intake.py.

**Interfaces:** `read_manifest(path: Path) -> bytes`; `main(argv: list[str] | None=None) -> int`;
Console `kix-cmdb = kix_mcp_server.cmdb_intake:main`.

- [x] Tests für reguläre Datei, Doppelschlüssel, Unicode-/JSON-Fehler, Symlink, FIFO,
  zu große Datei, falsche Endung und CLI-Exit 0/2 ohne Inhaltsausgabe zuerst schreiben.
- [x] Netzwerk per Socket-Monkeypatch verbieten; Source-URL und Anweisungstext bleiben Daten.
- [x] Descriptor nonblocking/NOFOLLOW öffnen und regulären Dateityp prüfen; begrenzt lesen.
- [x] argparse-Subcommand `inspect`; Summary nach STDOUT, kontrollierte Fehler nach STDERR.
- [x] uv-Lock aktualisieren; gezielte Tests grün bestätigen.

## Task 3: Exportkonvention und Abschluss

**Files:** README.md, ROADMAP.md, AGENTS.md, docs/cmdb-skill-integration.md,
docs/cmdb-intake.md, docs/use-case-readiness.md, docs/integration-validation.md.

- [x] Tatsächliche Archiv-/Upstreamstände, Skill-Konflikte und KIX-Lücken dokumentieren;
  keine internen Inventarwerte oder Zugangsdaten übernehmen.
- [x] Synthetisches gültiges JSON-Beispiel, CLI-Ergebnis und die fehlenden Producer-Adapter erklären.
- [x] locked Sync, Ruff Check/Format, pytest --cov, Build; unabhängige Nachprüfung.
- [x] Geprüften Schritt automatisch committen/main fast-forward/tag/push/CI; tatsächliche
  Ergebnisse nachtragen, erforderlichen Doku-Folgecommit ebenfalls prüfen. Kein Retag.

## Ausführungsnachweis

Task 1/2: fehlendes Modul zunächst rot bestätigt, danach 55 fokussierte Tests grün.
Gesamtsuite 963 Tests/100 % Coverage, Ruff und Build erfolgreich; unabhängige Prüfung ohne Befunde.
Ruling: Neuer normalisierter JSON-Vertrag statt implizitem Import des noch nicht stabilen
Skill-YAML-/Python-Formats; dadurch bleiben Producer-Adapter ein expliziter Folgeschritt.
Nutzerentscheidung zur CMDB-Führung während der Arbeit erfasst und in Spec/Doku übernommen.
Release v0.20.0 als historical-commit veröffentlicht; main-/Tag-CI auf Ubuntu/macOS erfolgreich.
