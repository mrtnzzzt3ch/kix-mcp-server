# Customer Research Contexts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Getrennte, private Rechercheprofile und belegte Grenzen im Kundenbeziehungsablauf.
**Architecture:** context.py für immutable Auswahl/Metadaten; context_config.py für private
Dateiquelle/ContextSettings; bestehende Reader-/Writerklassen erben Basis, Diagnose optionaler Kontext.
**Tech Stack:** Python3.13, uv, Pydantic Settings, HTTPX, python-dotenv, pytest/Ruff.
**Spec:** ../specs/2026-11-29-customer-contexts-design.md

## Global Constraints

Keine Live-Aufrufe/Secrets/Business-Writes oder Rollenänderung. Keine Migration vorhandener
Plans/Pending. Unset Legacy unverändert, Contextmodus nur Recherche, keine Tenantgarantie.

## Review Focus

- CWD-/Env-/Init-/Secretfile-/Interpolation-Fallback darf niemals fremde Credentials/Policy wählen.
- Invalides/missing/symlink/zu offenes Profil muss vor Auth scheitern, keine Rohwerte ausgeben.
- Auswahl muss pro Prozess gebunden bleiben; Konfigurationsrotation ist kein Kontextwechsel.
- Writer/Seed und Legacy-GET-Mutatoren müssen selbst bei alten enabled-Flags früh blockieren.
- Ticketorg/Primärorg/Mitgliedschaft und403/401 dürfen nicht zu Kundenzuordnung/Teil-Erfolg verschmelzen.

## Task1 – Auswahl/Diagnose und Readerquelle

Files: context.py, context_config.py, config.py, *_config.py, models/diagnostics.py,
tools/diagnostics.py, tools/common.py, server.py; tests/test_contexts.py und conftest.py.
- [x] Rote Profil-/NoFallback-/Privacy-/Frozen-/Diagnosetests.
- [x] Cached Auswahl nur Metadaten, strikte private Readerquelle ohne Interpolation/Fallback.
- [x] Reader/Policies in ContextSettings überführen, Defaultverträge erhalten.

## Task2 – Operationsgrenzen und Kundenabläufe

Files: writes/config.py, asset_config.py, seed/config.py; tests/test_contexts.py,
tests/test_customer_context_workflows.py.
- [x] Rote Write-/Seed-/FAQ-/Attachment-Blocktests vor Auth; keine Stateanlage.
- [x] Quellenprefix-Grenze implementieren, keine alten Pläne/Pending verschieben.
- [x] Zwei synthetische Profile mit gleichen IDs, getrennten Logins/Policies und falschen
  CWD-/Env-Werten über MCP prüfen; explizite Beziehungen/403/401 erhalten.
- [x] Echter STDIO-Kontext und Invalid-Startup redigiert, Legacy-Digests/Default39 unverändert.

## Task3 – Doku und Veröffentlichung

Files: docs/customer-contexts.md, README/AGENTS/ROADMAP und Integrations/API/Kompatibilitätsnachweis,
.gitignore/.env.example, pyproject.toml/uv.lock, Beispielversion0.1.2+Hostgrenze<0.27.
- [x] Einrichtung ohne echte Daten, Herkunfts-/Rechte-/GET-/Pending-/Dateirechtegrenzen dokumentieren.
- [x] Locked Sync, Ruff, volle Coverage, beide Builds und reale No-Dev-Corewheel-Runtime.
- [x] Unabhängiges Review; commit/main/tag/push/CI und Ergebnisnachtrag.

## Ledger

Preflight: bestehende API-Verträge genügen; neue Rechercheprofile konservativ ohne Write-
State/Migration. Kein tatsächliches Operatorprofil anlegen/ändern, nur Tests/Beispiele.

Task1:8 rote Profil-/Diagnose-/Fallbacktests beobachtet (9 reine Errorfälle schon zuvor ohne
Credentials gesperrt); danach66 Kontext-/Modul-/Serverprüfungen grün. Fehlende/ungültige
Readerdaten sind keine Fehlermeldung mit Rohwerten, keine CWD-Dateiquelle konstruiert.
Task2:44 fokussierte Kontext-/Kundenworkflowtests grün, Review ohne Befund mit denselben44.
Zusätzlich Kommentare/lokale Passwortrotation und leere Datei ohne GlobalFallback geprüft.
Task3:1202 Tests/100% Statements/Branches. Keine offenen Review-Minors. Build/CI folgen.
Ruling: BaseModel-Validierung auf eigener Datei-EnvSource statt settings_customise_sources —
installiertes BaseSettings konstruiert DotEnvquellen vor dem Hook; nur so wird auch ein
unnötiges Öffnen der CWD-Secrets vermieden. Kosten: kleine eigene Initialisierungsgrenze,
mit Legacy- und Fehlerpfaden vollständig getestet.
Ruling: Kontextmodus zunächst ohne Business-Writes/Legacy-GET-Mutatoren — keine neue
Journalspeicherung, die alte Pending-Ausgänge umgehen könnte; Kosten: schreibfähige
Kundenkontexte benötigen eine eigene folgende Bindungs-/Migrationsetappe.

Release historical-commit/v0.26.0: main-CI46267305121 und Tag-CI46267305144 Ubuntu/macOS grün.
Ruff192 Dateien/Locked Sync/beide Builds/Runtimekontext geprüft; Ergebnisnachtrag separat.
