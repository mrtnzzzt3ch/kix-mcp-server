# Source Neutrality Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Quellenneutraler Asset-Erweiterungspunkt und separat installierbarer Legacy-Adapter.
**Architecture:** Neutrale Modelle/JSON-Basis; explizite unveränderte Legacycodec-Modelle;
kleiner lazy Exportshim und separates uv-Beispielpaket, keine neue Ausführungsschicht.
**Tech Stack:** Python3.13/uv/Pydantic/HTTPX/pytest/Ruff; PyYAML nur Beispiel direkt.
**Spec:** ../specs/2026-11-29-source-neutrality-design.md

## Global Constraints

Keine neuen MCP-/KIX-Operationen oder Live-Aufrufe; None-Felder auslassen; Legacy-Digests,
Approvals/Pending unverändert. Keine automatische Adapterinstallation/Quellvertrauensprüfung.

## Review Focus

- Neue Provenienz darf keine Root-/unselektierten Änderungen oder Approval-Umgehung erlauben.
- Koexistenz beider Provenienztypen darf keine Mehrdeutigkeit schaffen.
- Legacy-Umzug darf alte Wire-/Validierungs-/Pendingregeln nicht erweitern.
- Ohne Beispielpaket müssen Server/JSON-Funktionen funktionieren; nur Export klar scheitern.
- Core-Distribution darf Adapter weder im Wheel noch sdist einschmuggeln; Devtests müssen
  den separat installierten Adapter wirklich prüfen, nicht Kopien im Core.

## Task1 – Neutrale und Legacy-Provenienz

Files: models/{asset_guards,provenance,legacy_intake,legacy_provenance,cmdb_intake,cmdb_plans,
asset_writes}.py; writes/{asset_ops,asset_store}.py; tests/test_source_neutrality.py.
- [x] Vor Umzug Legacy-intake-Proposal-SHA erfassen; rote neutrale Modell-/Grenztests.
- [x] Modelle/Reexports extrahieren, optionale Provenienz und gemeinsame Schutzprüfungen.
- [x] Mock-Prepare/Show/Approve/Execute/Replay, Drift/Tamper/Expiry/Pending prüfen.

## Task2 – Separates Beispielpaket

Files: cmdb_contracts.py, cmdb_export.py, cmdb_{reconcile,prepare}.py;
examples/systemanalyse-adapter/pyproject.toml und src/kix_systemanalyse_adapter/{__init__,adapter}.py;
pyproject.toml/uv.lock; tests/test_source_neutrality.py; CI.
- [x] Rote Adapter-unabhängige JSON-/Import-/Paketgrenztests.
- [x] JSON-Parser lösen, YAML-Code unverändert verschieben, lazy Shim mit klarem Fehler.
- [x] uv-Workspace+Dev-Paket; ohne Dev kein Beispiel; keine direkte PyYAML-Core-Abhängigkeit.
- [x] Bestehende Adaptertests, separate Coverage und tatsächliche Wheel-/sdist-Grenzen prüfen.

## Task3 – Dokumentation und Veröffentlichung

Files: README/AGENTS/ROADMAP, docs/source-neutrality.md, project-boundaries, Kompatibilität/
Integration/API-Nachweise, Version0.24.0.
- [x] Einschränkungen/Installation/Legacy/Erweiterungspunkt/kein neues MCP-Provenienzargument erklären.
- [x] Locked Sync, Ruff, vollständige100%-Coverage, beide Distributionen, unabhängiges Review.
- [x] Commit/main/tag/push, CI abwarten, tatsächlichen Nachweis separat nachtragen.

## Ledger

Preflight: keine neuen APIs; Beispielpaket im bestehenden Repository nur für kompatiblen
Adapter/Test, keine Integration der fremden Skillprojekte. Legacy-Digests vor Änderung pinnen.

Task1: complete —9 rote neutrale/Importtests vor Implementierung; neue Modelle und gemeinsame
Schutzkette, pre-intake- und intake-Digests unverändert. 25 neutrale Tests grün.
Task2: complete — Paket-/Missing-Adapter-Tests zuerst rot, separate Distribution und Shim;
183 Legacy-/Bridge-/Exporttests grün. Corewheel ohne Dev/Adapter real installiert geprüft.
Task3:1116 Tests/100% Statements/Branches, Review ohne Befund. Abschlussprüfung/Release folgen.
Ruling: Legacy-Manifest1 bleibt strikt statt still seine Producer-/Evidencevalidierung zu
lockern — verhindert Umdeutung alter Pläne; Kosten: generische Anwendungen nutzen den
neutralen optionalen Erweiterungspunkt oder normale MCP-Assetargumente, keinen neuen Universalimport.
Keine offenen Review-Minors. Keine API-/Live-Operationen oder Schalteränderung.

Release vor der Historienbereinigung/v0.24.0: main-CI46256405809 und Tag-CI46256405990 Ubuntu/macOS grün.
Locked Sync/Ruff179 Dateien/beide Builds/Paketprüfungen erfolgreich; Ergebnisnachtrag separat.
