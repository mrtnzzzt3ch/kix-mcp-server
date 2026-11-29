# Desktop-Installation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans; native Umsetzung.

**Goal:** Installierbare Recherche-Erweiterung und menschenlesbarer Dokumentationseinstieg.
**Architecture:** MCPB/UV + Core-Wheel; versiegelte GUI-Leserkonfiguration im Prozessspeicher.
**Tech Stack:** Python3.13, uv, FastMCP, Pydantic, pytest, ZIP, MCPB0.4.
**Spec:** ../specs/2026-11-29-desktop-installation-design.md

## Global Constraints

Keine neuen KIX-Geschäfts-Writes oder Endpunkte; vorhandene Sicherheit/CLI erhalten.
Keine Lizenzdatei/-behauptung. Erstes Desktop-Ziel macOS. Kein Offline-/GUI-Live-Nachweis
allein aus Paket-/STDIO-Tests ableiten. Native Umsetzung im vorhandenen Feature-Branch;
Autonomieauftrag ersetzt erneute Routinefreigaben.

## Review Focus

- Geerbte Writer-/FAQ-/Attachment-Schalter dürfen das Desktop-Profil nicht öffnen.
- Fehler, repr, Prozessargumente und Paket enthalten keine Zugangsdaten.
- Ungültige GUI-Konfiguration darf nicht auf CWD/.env oder andere Kontexte zurückfallen.
- Kontext kann nach initialer Bindung nicht auf einen anderen Leser wechseln.
- Paket muss außerhalb des Checkouts mit Runtime-Abhängigkeiten wirklich über STDIO starten.

## Task1: Desktop-Konfiguration und Speicherprovider

Dateien: context.py, context_config.py, desktop.py, tests/test_desktop.py, tests/conftest.py.
- [x] Tests für Bindung, keine Fallbacks/Dateischreibungen, fehlerhafte Felder, Redaktion,
  Writer-/FAQ-/Attachment-Sperre, Discovery/Tool-Aufruf und unveränderte Dateikontexte schreiben.
- [x] Neue Tests zunächst rot ausführen.
- [x] ResearchContext.directory optional machen; internen einmaligen Speicherprovider binden.
  Desktop-Einstieg liest ausschließlich KIX_DESKTOP_-Felder und startet festes Rechercheprofil.
- [x] Tests grün ausführen, Coverage-Lücken durch relevante Grenztests schließen.

## Task2: Paket und Installationsnachweis

Dateien: desktop/manifest.json, scripts/build_desktop_bundle.py,
 scripts/check_desktop_bundle.py, tests/test_desktop_bundle.py, .github/workflows/ci.yml.
- [x] Paketvertrag vor Implementierung testen: Allowlist, Manifest, Lock, keine Secrets/Adapter.
- [x] Build aus Core-Wheel, separatem gesperrtem Runtimeprojekt und festem Manifest erzeugen.
- [x] Offizielles Schema gepinnt prüfen, Paket entpacken und echten STDIO-Prozess testen.
- [x] CI um Paketbuild/-check und Upload erweitern.

## Task3: Menschlicher Einstieg und Abschluss

Dateien: README.md, docs/index.md, docs/installation.md, docs/developer-toolkit.md,
 docs/desktop-live-pilot.md, ROADMAP.md, docs/integration-validation.md, Versionsdateien.
- [x] Bestehende README als technische Referenz erhalten; kurze neue Eingangstür schreiben.
- [x] GUI-Installationsschritte, Fehlerhilfe, klare Testgrenze/Live-Pilot und Toolkit-Entwurf.
- [x] Version0.27/Beispiel0.1.3 aktualisieren, alle Pflichtchecks/Bauten ausführen.
- [x] Frisches unabhängiges Review; Befunde beheben. Commit/main/Tag/Push/CI; tatsächliche
  Ergebnisse nachtragen und Doku-Folgecommit samt CI abschließen.

## Ausführungsledger

- Task1 RED: fehlender desktop-Import; GREEN: eigene Leserwerte, statische Fehler, keine
  Fallbacks, MCP-Discovery/-Aufruf und Legacy-Dateikontexte geprüft.
- Task2 RED: fehlendes Manifest; GREEN: offizielles Schema und entpackter STDIO-Start.
- Ruling: Registry-Lock im Builder standardmäßig online, optional --offline. Ein frisches
  uv-sync muss nicht alle Resolver-Metadaten cachen; CI darf das Netz dafür verwenden.
- Ruling: keine GUI-Installation mit echten Zugangsdaten automatisiert. Es fehlt ein
  beobachteter Betreiberlauf; Paket-/Protokolltests bleiben klar davon getrennt.
- Task3:1219 Tests/100%Coverage, Ruff204 Dateien, beide Builds, Paket- und no-dev-Checks grün.
  Frisches unabhängiges Review ohne Finding. Veröffentlichungsabschluss folgt unten im Nachweis.

- CI-Befund:0.27.0-Schemapin enthielt Textübernahme-Newline. Originalbytes separat heruntergeladen
  und verglichen; Regressionstest RED. Korrektur als0.27.1, kein Tag-Umschreiben.
- Ruling: verifiziertes macOS-CI-Artefakt nach erfolgreichem Taglauf als Release-Download anbieten;
  damit braucht der normale Installationsweg keine Actions-Navigation/Artefakt-ZIP.

- Abschluss:0.27.1/historical-commit main-/Tag-CI grün auf beiden Plattformen. Verifiziertes macOS-
  Artefakt samt Prüfsumme als Release bereitgestellt; Links/Hash in integration-validation.
- Neue CI-Warnung Node20-Upload: offiziellen v7.0.2-Commit/Node24 geprüft und im Doku-Folge-
  commit gepinnt. Kein Runtime-/Paket-/Tagwechsel; vollständige Folge-CI abwarten.
