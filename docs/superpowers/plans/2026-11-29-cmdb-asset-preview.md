# CMDB Asset Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Geprüfte, ausdrücklich ausgewählte CMDB-Deltas in eine vorhandene lokale Asset-Vorschau überführen.
**Architecture:** Selection-/Guard-/Provenienzmodelle, frischer Reader-Abgleich, intern
erweiterte bestehende Writer-Vorbereitung; keine neue Ausführungsschicht.
**Tech Stack:** Python3.13, uv, Pydantic>=2.12, HTTPX, pytest/Ruff.
**Spec:** [Design](../specs/2026-11-29-cmdb-asset-preview-design.md).

## Global Constraints

- Kein Live-Business-POST, keine Schalter-/Rechteänderung, keine neue Asset-Anlage.
- Complete-Source, Manifest-/Binding-/Reportdigests und explizite Auswahl; max16 Felder.
- Writer-Opt-ins/Actor/Ziel/Profil vor Auth und erneut nach Preflight prüfen.
- Frischer Reader→Writer-Snapshot inklusive Metadaten/Data/Schema; keine atomare Garantie.
- Provenienz in Proposal-Digest; legacy None darf Serialisierung nicht verändern.
- Eigene Show/Approve/Execute-Kette beibehalten, TTL900/Pending/Readback unverändert.
- CLI nur Metadaten, kein approve/apply und keine Werte in Fehlern/STDOUT.

## Review Focus

1. Stale/gefälschte Vergleichsberichte nie als Eingabe zur Vorschau vertrauen.
2. Source O/fehlend/same und Konflikt ohne replace_conflict dürfen keinen Plan erzeugen.
3. Root-/ungemappte/unfreigegebene Änderungen dürfen keinen Writer-Aufruf erreichen.
4. State-/Data-/Konfigurationsdrift zwischen Reader und Writer muss vor Persistenz scheitern.
5. Legacy-Digests sowie neue provenienzgebundene Approval/Execute-/Replay-Regeln müssen bestehen bleiben.

## Task 1 – Modelle und Kompatibilität

Files: models/cmdb_plans.py, models/asset_writes.py, cmdb_files.py,
cmdb_reconcile.py, tests/test_cmdb_prepare.py.

- [x] Rote Tests: Legacy-Wire-Digest, neue Provenienz, deterministische Reportbytes,
  State-/Datahash und strikte Selection/Guard-Grenzen schreiben.
- [x] Gemeinsame JSON-Bytefunktion, Modelle und optional ausgeschlossenes intake ergänzen.

## Task 2 – Guarded Writer und Bridge

Files: writes/asset_ops.py, writes/asset_store.py, cmdb_prepare.py,
tests/test_cmdb_prepare.py, tests/test_asset_writes.py.

Interfaces: async prepare_from_manifest(raw,binding_raw,selection_raw)->dict;
prepare_update(...,intake=None,expected_snapshot=None) intern optional ergänzen.

- [x] Erst rote Tests für frisch gebundenen Ablauf, Auswahlfehler und Reader→Writer-Drift.
- [x] Vorabprüfung, frischer Vergleich und selektierte Attribute implementieren.
- [x] Vorhandene Writer-Guard-/Preserve-/Persistenzkette erweitern, Provenienz im lokalen show.
- [x] Mock-End-to-End inklusive fehlender Approval, Approval/Execute, Quittungsreplay und Tamper prüfen.

## Task 3 – CLI und Abschluss

Files: cmdb_intake.py, README/ROADMAP/AGENTS/Integrations-/API-Dokumentation,
docs/cmdb-asset-preview.md, pyproject.toml/uv.lock.

- [x] CLI prepare-update mit Auswahl, nur Metadatenausgabe, lazy und kontrollierte Fehler testen.
- [x] Syntaxbeispiel und Digestverfahren, Source-Snapshot-/Freshnessgrenze dokumentieren.
- [x] locked Sync, Ruff, volle pytest-Coverage, Build und unabhängiges Review.
- [x] Dauerfreigabe: commit/main fast-forward/tag/push/CI, echte Ergebnisse nachtragen,
  Doku-Folgecommit prüfen; keinen Release-Tag umschreiben.

## Ausführungsnachweis

Rote Auswahl-/Drift-/Scope-Tests vor Implementierung beobachtet und behoben.
186 fokussierte Tests bestanden; unabhängiges Review ohne Befunde, 106 Writer-/Bridge-Tests
dort separat bestanden. Lokale Opt-ins nur als Booleans geprüft: allgemeiner Writer und
Asset-Update deaktiviert. Keine Aktivierung, kein Live-Vorschauversuch/Business-POST.

Gesamtabnahme: 1080 Tests, 100 % Statements/Branches, Ruff/Locked Sync/Build erfolgreich;
zwei bekannte Authlib-Warnungen. Veröffentlichungsergebnisse im Integrationsnachweis.

Release v0.22.0: historical-commit; main-CI46250064226 und
Tag-CI46250064305 auf Ubuntu/macOS erfolgreich. Ergebnisnachtrag separat, Tag unverändert.
