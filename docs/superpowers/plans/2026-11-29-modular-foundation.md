# Modular Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement inline.

**Goal:** Produktgrenze klären und fachneutrale Infrastruktur aus Ticket/Seed lösen.
**Architecture:** Kleine gemeinsame Module, direkte Domänenabhängigkeiten, kompatible Re-Exports.
**Tech Stack:** Python3.13, uv, Pydantic, HTTPX, pytest/Ruff; keine neuen Abhängigkeiten.
**Spec:** ../specs/2026-11-29-modular-foundation-design.md

## Global Constraints

Keine Live-Aufrufe, Transport-/Tool-/Wireformatänderung, Rechte-/Schalteränderung oder neue Repos.
Bestehende Pläne/Digests/TTL/Pending erhalten; alte Seed-Imports kompatibel halten.

## Review Focus

- Re-Exports dürfen weder Wire-Digests noch strikte Validierung ändern.
- Datei-Extraktion muss Ownership/Modus/Symlink/fsync/atomaren Ersatz erhalten.
- Session-Extraktion erhält Cleanup bei Auth-/Request-/Logout-Fehlern.
- Unabhängige Domänen dürfen keine Ticketmethoden versehentlich verlieren, die sie verwenden.
- Keine Behauptung vollständiger Entkopplung, solange Import-/Provenienzadapter noch gekoppelt sind.

## Task 1 – Neutrale Seed-Basis

Files: models/base.py, local_files.py, cli.py; seed/{journal,cli}.py; models und writes Imports.
- [x] Architektur-/Kompatibilitätstest schreiben: keine allgemeinen Seed-Imports, gleiche Klasse,
  alte Re-Exports, gleiche private Dateibytes und Modellserialisierung.
- [x] Rot beobachten, Implementierung extrahieren und direkte allgemeine Imports umstellen.
- [x] Seed-/Writer-/Legacy-Digest-Tests ausführen, Ergebnis dokumentieren.

## Task 2 – Neutrale Reader-/Session-Basis

Files: api/session.py, api/client.py, unabhängige api Clients, tools/common.py, tools Imports.
- [x] Tests für neutrale Basisklasse und Konfigurationsimport vor Implementierung schreiben.
- [x] Rot beobachten; bisherigen Lebenszyklus unverändert extrahieren, Domänen umstellen.
- [x] Vollständige Suite/STDIO/Fehlergrenzen prüfen; kein Live-Test nötig.

## Task 3 – Produktdokumentation und Abschluss

Files: README, ROADMAP, AGENTS, docs/project-boundaries.md, Integrations-/Kompatibilitätsdoku,
pyproject.toml/uv.lock.
- [x] Reihenfolge, Legacy-Grenzen und offene Kunden-/Installationsfragen klar dokumentieren.
- [x] uv sync --locked, Ruff check/format, pytest --cov, uv build.
- [x] Unabhängiges Review, Version0.23.0 commit/main/tag/push, CI abwarten, Nachweis nachtragen.

## Ledger

Preflight: Schnittstellen klar, keine neuen APIs. Umsetzung im vorhandenen Checkout auf eigenem
Branch entsprechend Nutzerumfang; kein weiteres Repository/Worktree außerhalb dieses Pfads.

Task1: complete — Architekturtests RED, Extraktion, Seed-/Writer-/Research-Fokus125 grün.
Task2: complete — neutrale Session-/Toolkonfiguration, 1090 Gesamttests mit100% Coverage;
zusätzlicher echter Importprozess zeigt Serverkomposition ohne Seed-Laufzeit, Architektur11 grün.
Task3: Produktgrenze/Legacy/Migrationsreihenfolge dokumentiert, vollständige Abnahme folgt.
Ruling: erste Etappe bewusst kompatible Infrastruktur statt gleichzeitiger Adapterentfernung —
verhindert Bruch vorhandener0.22-Pläne/CLI; Kosten bei Fehleinschätzung: Legacy-Abhängigkeiten
bleiben eine weitere Etappe erhalten. Vollständige Entkopplung ausdrücklich nicht behauptet.

Task3: Review ohne Befund;1091 Tests/100% Coverage,165 Dateien Ruff, Locked Sync/Build grün.
Keine offenen Review-Minors. Veröffentlichung und tatsächliche CI-Ergebnisse folgen.

Release vor der Historienbereinigung/v0.23.0: main-CI46254263498 und Tag-CI46254263700 Ubuntu/macOS grün.
Ergebnisnachtrag separat, Tag unverändert.
