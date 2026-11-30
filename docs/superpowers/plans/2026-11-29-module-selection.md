# Module Selection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans inline.

**Goal:** Explizite, lazy komponierte KIX-Toolmodule mit kompatiblem Standard.
**Architecture:** Feste Registry in modules.py, separate ModuleSettings in module_config.py,
kleine Serverkomposition; keine Änderungen an Toolfunktionen/API/Writes.
**Tech Stack:** Python3.13, uv, Pydantic Settings, FastMCP, pytest/Ruff; keine neuen Abhängigkeiten.
**Spec:** ../specs/2026-11-29-module-selection-design.md

## Global Constraints

Default39 Tools/Reihenfolge/Schema/Annotationen erhalten. server_info immer lokal. Kein .env-
oder Credentialladen bei Start, keine API-/Rechte-/Gateänderung und keine Live-Aufrufe.

## Review Focus

- Ausgeblendete Tools dürfen nicht nur aus Discovery verschwinden, sondern müssen unaufrufbar sein.
- Fehlerhafte Konfiguration darf nicht auf Default/alle Module zurückfallen oder Secrets ausgeben.
- Teilprofile dürfen keine impliziten Write-/Querverweismodule hinzufügen.
- Lazy Imports müssen real im frischen Prozess wirken, nicht nur in Tests voller bereits geladener Module.
- Beispielkompatibilität muss Host0.25 zulassen, ohne seine früheren Grenzen unbeabsichtigt zu ändern.

## Task1 – Konfiguration und feste Registry

Files: module_config.py, modules.py, server.py; tests/test_modules.py.
- [x] Rote Modul-/Default-/Fehler-/Import-/Prioritytests schreiben und beobachten.
- [x] 15 feste Namen, JSON-Prozesskonfiguration, keine Duplikate/überlange Listen, statische Imports.
- [x] Toolgruppen mit bisherigen Annotationen in kanonischer Reihenfolge registrieren;
  main kontrollierte STDERR/Exit2-Fehler, kein Transport bei Invalid.
- [x] Jedes Modul, unbekannter Call, Write-/FAQ-Gates, Python-/Env-Vorrang und Schema/Stdio prüfen.

## Task2 – Dokumentation und Abnahme

Files: .env.example, README/AGENTS/ROADMAP, docs/modules.md und Projekt-/Integrations-/API-
Nachweise, pyproject.toml/uv.lock, Beispielpaket-Metadaten/Packagechecks.
- [x] Lesende Asset-/Ticket-/Diagnoseprofile, Prozess-Environment und Neustart erklären.
- [x] Querverweise/connection, keine Rollen-/API-/Tenantisolation oder CLI-Sperre ausdrücklich dokumentieren.
- [x] Hostkompatibilität Beispiel0.1.1 bis<0.26, kein Formatcodewechsel.
- [x] Locked Sync, Ruff, vollständige Coverage, beide Builds/Paket-/Core-Runtimechecks.
- [x] Unabhängiges Review, commit/main/tag/push/CI, Ergebnisnachtrag separat.

## Ledger

Preflight: kanonische Toolreihenfolge aus0.24 sichern; unveränderte Annotationen an Originalfunktionen.
Prozessvariable statt .env, damit Start keine Credentialdatei lädt. Vorhandener Checkout/eigener
Branch, keine neuen Repositories oder externen Konfigurations-/Infrastrukturänderungen.

Task1:15 rote Profil-/Fehlertests beobachtet;57 Discovery-/Server-/STDIO-Verträge danach grün.
Ruling: expliziter JSON-Parser statt BaseSettings für die eine Prozessvariable — reproduzierter
JSONnull→Default15-Fallback wäre unsicher; direktes Modell weist None korrekt ab. Kosten:
separater kleiner Parser, bewusst nur exakte Prozessvariable statt .env/Settingsquellen.
Kein Gate oder KIX-Zugriff geändert. Weitere Gesamtabnahme/Review folgt.

Task1: complete —40 Modultests inkl. Rekursion/Null/realem Invalid- und Profil-STDIO-Prozess.
Task2:1156 Tests/100% Statements/Branches,185 Dateien Ruff/Locked Sync, beide Builds und echte
Corewheel-No-Dev-Runtime grün. Review ohne Befund; keine offenen Review-Minors.
Veröffentlichung/CI-Ergebnisnachtrag folgt; keine Live-/Konfigurationsänderung außerhalb Repository.

Release vor der Historienbereinigung/v0.25.0: main-CI46259407342 und Tag-CI46259407513 Ubuntu/macOS grün.
Ergebnisnachtrag separat, Tag unverändert. Keine offenen Review-Minors.
