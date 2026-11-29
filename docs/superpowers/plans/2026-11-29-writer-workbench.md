# Writer-Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans; native Umsetzung
> mit einem unabhängigen Gesamt-Review vor Veröffentlichung. Dieser Plan dokumentiert
> die native Umsetzung; Ausführungsstand und Entscheidungen siehe Ledger unten.

**Goal:** Bestehende KIX-Schreiboperationen ohne Checkout einrichten und unabhängig lokal freigeben.
**Architecture:** Eigenes MCPB-Paket, versiegeltes Betreiberprofil, gemeinsame private Ablage,
kleiner offline arbeitender Terminalhelfer; bestehende Geschäftsverträge bleiben erhalten.
**Tech Stack:** Python 3.13, uv, FastMCP 2, Pydantic 2, MCPB 0.4, Python-Standardbibliothek.
**Spec:** ../specs/2026-11-29-writer-workbench-design.md

## Global Constraints

- Recherchepaket/default 39 Tools, alte CLI-Verträge und historische Digests unverändert.
- Keine neuen KIX-Endpunkte/Geschäftsoperationen, keine Rechte-/Secret-Migration.
- Zunächst macOS-Paket; keine native GUI-/Windows-/Sandbox-Garantie.
- Konkrete Live-Schreibfreigabe separat; keine Genehmigung über MCP oder HTTP.
- Ohne aktiviertes geprüftes Profil vor Auth scheitern; niemals Leser-/Seed-/env-Fallback.
- Alle bisherigen Pending-/TTL-/Snapshot-/Schema-/Rückprüfungen erhalten.

## Review Focus

- Zwei Prozesse/Profile derselben API dürfen vorhandene lokale Zielsperren nicht umgehen.
- Ein Ziel-/Policywechsel darf weder alte Freigabe übernehmen noch den falschen Writer benutzen.
- Paketupdate/fehlende Runtime darf keinen neuen leeren Journalpfad erzeugen.
- Der Helfer darf fremde Inhalte nicht als Shell-/Terminalanweisungen ausführen.
- Ein synthetischer Paketnachweis darf keine echte GUI-/KIX-Schreibprüfung vortäuschen.

## Task1: Ablageresolver und rückwärtskompatible Planbindung

**Files:** Create write_storage.py und models/local_binding.py; modify models/write_plans.py,
models/asset_writes.py, writes/service.py, notes.py, states.py, state_guard.py, asset_store.py,
asset_ops.py; tests/test_workbench_storage.py und bestehende Legacy-Digesttests.

**Interfaces:**
- `LocalPlanBinding(workspace_id, context_id, profile_sha256)`: strikte unveränderliche IDs/Hash.
- Optionales `local_binding=None` an TicketProposal/NoteProposal/StateProposal/AssetProposal;
  None via exclude_if vollständig aus Serialisierung ausschließen.
- `ticket_directory() -> Path`, `asset_directory() -> Path`: gebundene Workbench-Ablage oder
  die bestehenden DIRECTORY-Konstanten; keine dynamische Umgebungsauflösung je Zugriff.
- `validate_plan_binding(binding) -> None`: Workbench fordert exakte aktive Bindung;
  Legacy-Ausführung akzeptiert nur ungebundene Pläne. Inspektion bleibt ohne Ausführung möglich.

- [x] RED: Defaultpfade/alte Hashes unverändert; alle direkten Schreibpfade nutzen Resolver;
  zwei Profilkontexte/Prozesse teilen API-Zielsperre; fremde Workspace-/Kontext-/Policybindung
  blockiert. Symlink/0700/0600/Lock/unklares Pending über Neustart erhalten.
- [x] Tests rot ausführen; kleinste Resolver/Bindung implementieren; Tests grün ausführen.
- [x] Neue optionale Felder beim Persistieren binden und vor Approval/Request erneut prüfen.
  Änderungen an `None`-Serialisierung durch eingefrorene alte Digest-Fixtures abfangen.
- [x] Kein alter Plan wird importiert; Abbruch meldet den notwendigen alten Betreiberabgleich.

## Task2: Striktes Profil und isolierte Writer-Konfiguration

**Files:** Create workbench_config.py, models/workbench.py; modify context_config.py;
create tests/test_workbench_config.py.

**Interfaces:**
- `WorkbenchProfile`: exakt die Felder der Spec, schema_version 1, HTTPS-/Login-Validatoren,
  feste fünf Operationsnamen und bisherige Ticket-/Asset-Grenzen.
- `load_workbench_profile(path) -> WorkbenchProfile`: private Datei, höchstens 65536 Bytes,
  keine Symlinks, unbekannten/duplizierten Schlüssel; unveränderlicher kanonischer Digest.
- `bind_workbench(context_id, selected_profile, password)`: einmaliger Prozessbezug;
  Standardpfad nur bei ausdrücklich fehlender Dateiauswahl, kein Fehler-Fallback.
- `workbench_settings(settings_cls) -> dict`: nur KIX_WRITE_-Settings und explizite aktive
  Operation; keine env/dotenv/secrets-Quellen konstruieren. Passwort nicht in repr/Fehler/Profil.

- [x] RED: Fremde env/.env.write/.env.seed ignorieren; ungültig/fehlend/oversize/doppelte
  Schlüssel/falsche Klassenprofile vor Auth ablehnen. Inaktive Bereiche benötigen keine IDs.
- [x] RED: erster Ziel-/Kontobezug bleibt prozessgebunden; Profiländerung invalidiert alte
  Pläne; alle Recherchekontext-/Seed-/FAQ-/Attachment-Sperren bleiben bestehen.
- [x] Parser/Provider implementieren und Modelle gezielt an bestehende WriteSettings bzw.
  AssetWriteSettings adaptieren; Tests grün einschließlich historischer Einstellungen.

## Task3: Lokaler Einrichtungs- und Freigabehelfer

**Files:** Create workbench.py, workbench_review.py; create tests/test_workbench_review.py.

**Interfaces:**
- `ensure_workspace()`: private stabile Root mit einmaliger workspace_id, keine KIX-Verbindung.
- `install_review_launcher(python_path, entrypoint, root, context_id)`: atomarer privater
  .command-Helfer, ausschließlich feste gequotete Pfade; kein Secret/Plantext als Shellcode.
- `run_review(argv=None) -> int`: ausschließlich interaktive lokale Einrichtung/Inspektion/
  Approval. Verwendet bestehende inspect/approve-Funktionen hinter strenger LocalPlanBinding.

- [x] RED: Einrichtung vollständig offline; keine vorhandene Datei ohne explizite Bestätigung
  ersetzen. Abbruch/EOF/non-TTY erzeugen keine Approval-Datei. Ungültige Eingabe erlaubt Korrektur.
- [x] RED: tatsächliche gespeicherte Payload vollständig anzeigen, Steuerzeichen neutralisieren;
  keine Auth/externen Abrufe; abgelaufene/veränderte/unklare/fremde Pläne nicht freigeben.
- [x] RED: Update ändert nur Runtime-Verweis; fehlender Interpreter scheitert kontrolliert;
  Workspace-/Profile-/Pending-Dateien bleiben bytegetreu erhalten.
- [x] Helfer implementieren, bestehende CLI-Operationen weiterverwenden, Tests grün.

## Task4: Eigenes Writer-MCPB und menschenlesbare Einrichtung

**Files:** Create desktop_writer.py, desktop/writer-manifest.json, server/review.py im Bundle;
modify scripts/build_desktop_bundle.py/check_desktop_bundle.py und CI;
tests/test_desktop_writer.py, tests/test_desktop_bundle.py; docs/write-setup.md,
installation.md, index.md, ROADMAP.md, integration-validation.md und Versionsdateien.

**Interfaces:**
- `create_writer_server()` nur feste fünf Write-Module + `kix_writer_info`, elf Tools.
- `kix_writer_info`: lokale Version/Kontext/Einrichtungszustand/Helferpfad; keine Secrets,
  keine Credentials-Validierung/Auth und keine Aussage erfolgreicher KIX-Rechte.
- Eindeutiger Writer-Paketname; keine Änderung/Überschreibung des Recherche-Releases 0.27.1.

- [x] RED: parallele Discovery beider Erweiterungen ohne Namensüberschneidung; keine geerbten
  Module; Tools mit deaktivierter Operation scheitern vor Auth. Modell darf keine lokale
  Genehmigung anfordern/ausführen oder Profildatei verändern.
- [x] RED: Paket-Allowlist ohne Secrets/Adapter/Pläne/Journale; offizielles gepinntes Schema;
  extrahierte echte STDIO-Prozesse und offline Helferaufruf ohne Checkout/globales uv.
- [x] CLI-/Paketbau implementieren; Anfängerweg dokumentieren: installieren → Helfer/Profil
  einrichten → Konto lokal konfigurieren → Prepare → Helfer prüfen/freigeben → Execute.
- [x] Legacy-Umstieg, Betrieb ohne fremdes Konto, Doppelbetrieb und Update/Runtimeverlust
  erklären. Tatsächliche API-ID-Prüfung bleibt Betreiberaufgabe; keine Vollautomatik behaupten.
- [x] Vollständige Pflichtchecks, beide Builds, Paket-/Runtime-Checks und unabhängiges Review.
- [x] Funktionsversion erst nach Umsetzung/Prüfung veröffentlichen, Commit/main/Tag/Push/CI;
  Nachweise mit tatsächlichen Links nachtragen. Keine neuen Live-Writes ohne konkrete Freigabe.

## Separater Live-Pilot nach Implementierung

Einen Vorschlag auf bekanntem synthetischem Ziel vorbereiten und lokal tatsächlich prüfen.
Erst dann konkrete Freigabe für die ausgewählte einzelne Geschäftsoperation einholen.
Nach Ausführung Rückprüfung/Quittung; keine automatische Wiederholung bei unklarem Ausgang.
Diese Planungsfreigabe ist weder Schreibfreigabe noch bereits bestandener Pakettest.

## Ausführungsledger

- Umsetzung nativ im bestehenden Feature-Branch codex/writer-workbench-028; keine neue
  Repository-/Worktree-Struktur. Kein KIX-Zugriff oder Lesen tatsächlicher Konfigurationssecrets.
- RED/GREEN für neue Storage-/Profil-/Review-/Writer-/Manifest-Verträge dokumentiert durch
  zunächst fehlende Module/Manifest, anschließend positive und negative synthetische Tests.
- Ruling: Offline-Approval nutzt credentialfreie Policy-Objekte statt fingierter Passwörter.
  Bestehende Geschäftsprüfungen bleiben gemeinsam; nur die Credentials-Erzeugung wird getrennt.
- Ruling: Feld-/API-/Login-/ID-Eingaben im Helfer unmittelbar prüfen und Korrektur erlauben.
  Deutsche Texte bleiben lesbar, Unicode-/Terminalsteuerzeichen werden escaped.
- Echte entpackte Pakete starten über STDIO. Installierter Helfer läuft über ein tatsächliches
  Terminal-Pseudogerät ohne Checkout/globales uv/Python; nur synthetisches deaktiviertes Profil.
- Historische Digests/Default39/alte CWD- und CLI-Verträge bleiben grün. Zusätzliche Tests für
  alle Netzvorbereitungen, Asset-Manipulation nach Anzeige und Launcher-Shellzeichen.
- Erstes unabhängiges Review ohne belegten Sicherheitsdefekt/Blocker; Hinweise auf zusätzliche
  Tests und Eingabekorrektur aufgenommen. Finale QA und Nachreview anschließend erfolgreich.

- Finale lokale QA:1288 Tests/100% Coverage,4351Statements/990Branches; beide Builds,
  no-dev-Wheel-/Beispielgrenze und beide entpackten MCPBs samt tatsächlichem TTY-Helfer grün.
- Abschließendes unabhängiges Nachreview ohne relevante Findings/Blocker. Keine KIX-Live-
  Operationen oder echte private Konfiguration verwendet.
- Veröffentlichung: Commit `historical-commit`, Tag `v0.28.0`, main-CI `46282565652` und
  Tag-CI `46282565711` erfolgreich; beide MCPBs mit geprüften SHA-256-Dateien im
  [Release](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases).
  Tatsächlicher Writer-GUI-/KIX-Pilot bleibt offen.
