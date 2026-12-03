# CMDB Discovery und Validierung Implementation Plan

**Goal:** A+B mit nativer Linux-Einrichtung, ohne neue Geschäfts-Schreibpfade.
**Architecture:** feste Katalogclients, getrennte Schemapolicy, gemeinsame reine Prüfung.
**Tech Stack:** Python3.13, uv, HTTPX MockTransport, FastMCP, Pydantic.

Autonomer Auftrag: Ausführung inline; keine zusätzliche Freigabeschleife für Routineplanung.

- [x] Linux-Anleitung und Einstiege ergänzen; offizielle uv-Kommandos belegen.
- [x] Katalog-/Schemapolicy-Tests zuerst schreiben und fehlschlagen sehen.
- [x] API-/Modelle/Tools und lokale getrennte Gates implementieren.
- [x] Validierungsberichte/Prepare-Wiederverwendung mit Fehler-/Grenztests zuerst festhalten.
- [x] Gemeinsame Prüfung und MCP-Tools implementieren; historische Pläne unverändert.
- [x] Native Runtime-Abnahme ohne Dev-Paket in Ubuntu/macOS-CI ergänzen.
- [x] Discovery/Call/STDIO, vollständige Tests/100% Coverage, Ruff, Build und Distribution prüfen.
- [x] Dokumentation/AGENTS/Roadmap/API-Nachweis aktualisieren, Änderungen selbst prüfen.
- [x] main per Fast-forward, Featuretag, Push/CI, tatsächliche Ergebnisse nachtragen.


## Entscheidungen und Review

- Autorisierung: A+B am03.12 zur Umsetzung ab17 Uhr; Linux-Einrichtung zuvor ergänzt.
  Routineplanung/Tests/Veröffentlichung autonom gemäß AGENTS, keine weitere Freigaberunde.
- Ruling: separate Schema-ID-Freigabe statt aller Klassenschemata automatisch freizugeben;
  Wertprofile und bisherige Aufrufer bleiben unverändert. Neue Desktopfelder sind rein lesend.
- Ruling: Prüfwerkzeuge unter bestehenden Writer-Modulen; getrennte Writer-Identität wie
  Prepare, keine zusätzlichen Konten oder Reader-Fallbacks. Keine Planpersistenz bei Validate.
- Red/Green: neue Katalogfunktionen zunächst fehlend, neue Prüfwerkzeuge zunächst Unknown
  tool, neues Desktop-Gate zunächst false; nach Implementierung Verträge erfolgreich.
- Unabhängiges Review: ein P2 (breiter KixError-Catch) reproduziert mit fehlendem Workbench-
  Passwort/geändertem Konto/Workspace-ID; nur explizites Disabled wird jetzt Bericht,
  Konfigurations-/Bindungsfehler bleiben Toolfehler. Reviewer bestätigte Korrektur.
- Lokal nach Korrektur:1.405 Tests,100% Statement/Branch; zwei bekannte Authlib-Warnungen.
  Ruff, Format, Core-/Adapterbuild, Distributionsgrenze, echtes extrahiertes MCPB erfolgreich.
- Native installierte Core-Runtime ohne Dev-/Adapterpaket mit STDIO und CLI-Freigabe
  auf macOS geprüft. Linux via neuem CI-Schritt noch separat zu bestätigen; lokaler Docker-
  Daemon nicht verfügbar. Kein nativer Betreiber-/GUI-/Live-KIX-Pilot durchgeführt.


Veröffentlichung: `4d8ee0e3bc00d04b79f8d58c61948759ec49aa55`, Fast-forward auf main.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47149339180) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47150204702) Ubuntu/macOS
inklusive installiertem Core-/STDIO-/CLI-Schritt erfolgreich. [v0.31.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.31.0)
mit geprüftem macOS-Tag-Artefakt und Prüfsumme veröffentlicht. Keine Tag-Umschreibung.
Die frühere offene Linux-CI-Prüfung ist damit erfüllt; Betreiber-/GUI-/Live-Pilot bleibt offen.
