# Kontrollierter Testdatengenerator – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Einen separat startbaren Generator mit Offline-Vorschau und ausdrücklich freigegebenem, begrenztem KIX-Apply entwickeln.

**Architecture:** Der vorhandene MCP-Server bleibt lesend und registriert keine neuen Tools. Strikte Planmodelle erzeugen ausschließlich synthetische Tickets; ein getrennter CLI-Ablauf verbindet Writer, lokales Journal und lesende Rückprüfung. Schreibkonfiguration ist unabhängig vom bestehenden MCP-Zugang.

**Tech Stack:** Python 3.13, uv, Pydantic 2, HTTPX, argparse und Standardbibliothek; pytest, Ruff und bestehende CI. Keine neue Laufzeitabhängigkeit.

**Spec:** [Freigegebener Entwurf](../specs/2026-11-28-testdata-generator-design.md).

## Global Constraints

- Bestehendes Repository, keine Commits oder Pushes ohne weiteren Auftrag.
- Pilot exakt 3 neue Tickets mit je 1 internem Klartextartikel; Offline-Planung standardmäßig 3, zulässige Mengen 1–20.
- Keine Änderungen/Löschungen bestehender Tickets, keine Kontakt-/Benutzer-/Rollenanlage.
- Kein zusätzlicher MCP-Schreibzugriff, keine automatischen POST-Wiederholungen.
- Live-Apply erst mit getrenntem Schreibkonto, verifizierten IDs und nachgewiesener Begrenzung von Mail-/Automatisierungsnebenwirkungen.
- Die Nutzerfreigabe für das Vorhaben ist festgehalten; fehlende Live-Voraussetzungen sind kein Hindernis für Offline-Code und Mock-Tests.
- Keine Zugangsdaten, Journale, tatsächlichen Plan-Dateien oder Rohantworten ins Repository. Synthetische Fixtures sind zulässig.
- Keine Rückdatierung von Ticketzeiten; größere historische Datensätze bleiben Mock-Tests.

## Review Focus

1. Prozessabbruch nach erfolgreichem POST vor Journal-Update: nächster Lauf darf nicht erneut anlegen (Task 3).
2. Bestehende Titelkollision mit unpassendem Inhalt oder mehrere Treffer: nicht als erfolgreiche Anlage übernehmen (Task 3).
3. Geänderter Zielhost, Payload oder Zugang nach Vorschau: Apply muss vor Anmeldung scheitern (Tasks 1, 4).
4. Journal-/Plan-Symlinks und gleichzeitige lokale Prozesse: keine fremden Dateien überschreiben oder parallel senden (Tasks 3, 4).
5. Artikel-Teilfehler bei bereits angelegtem Ticket: unklarer Zustand bleibt sichtbar, keine automatische Reparatur (Tasks 2, 3).

---

## Dateien und Verantwortlichkeiten

- `models/seed.py`: SeedPlan, SeedItem, SeedResult, Konfigurations-/Payloadgrenzen.
- `seed/plan.py`: deterministische synthetische Inhalte, kanonische Darstellung und SHA-256.
- `seed/config.py`: getrennte lokale SeedSettings, kein Import-/Startzugriff auf .env.
- `api/seed.py`: SeedWriter mit genau belegtem Create-Vertrag, keine allgemeine HTTP-Schnittstelle.
- `seed/journal.py`: restriktives lokales Journal, atomare Speicherung, exklusiver Lauf-Lock.
- `seed/runner.py`: serieller Apply, Abgleich und unklare Ergebnisse.
- `seed/cli.py`: argparse, Offline-Plan/Apply und redigierte Ergebnisdarstellung.
- `tests/test_seed_plan.py`, `test_seed_writer.py`, `test_seed_journal.py`, `test_seed_cli.py`.
- Anpassen: `.gitignore`, `.env.example`, `pyproject.toml`, `uv.lock`, `AGENTS.md`, README, ROADMAP und API-/Prüfdokumentation.

## Task 1: Strikte Offline-Pläne und getrennte Konfiguration

**Interfaces:**
- `SeedPlan`: frozen, extra=forbid; version=1, run_id, normalized target_url, writer_login, items.
- `SeedItem`: ordinal, expected_title und Ticket-Payload; genau ein interner Artikel.
- `build_plan(*, run_id: str, target_url: str, writer_login: str, count: int = 3, queue_id: int, state_id: int, priority_id: int, type_id: int, channel_id: int, sender_type_id: int) -> SeedPlan`.
- `plan_digest(plan: SeedPlan) -> str`: SHA-256 über kanonisches JSON inklusive Ziel und Writer-Login, ohne Secrets.
- `SeedSettings`: HTTPS-URL mit bisherigen URL-Grenzen, writer_login, SecretStr password, Timeout 1–60; eigener Prefix KIX_SEED_, `.env.seed` erst bei Apply lesen.

- [x] Tests zuerst: gleiche Eingaben erzeugen gleiche Payload/Digest; Titel `[MCP-SEED:<run_id>:0001] Synthetic ticket`; nur synthetische Bodies.
- [x] Grenztests: 0/21 Tickets, bool statt ID, ungültiger Host, Logins mit Whitespace, ungültige Run-ID abweisen. Run-ID nur ASCII `[A-Za-z0-9_-]{1,32}`, IDs positiv strikt int.
- [x] Tests: Artikel fix CustomerVisible=0, DoNotSendEmail=1, NoAgentNotify=1, ContentType=`text/plain; charset=utf-8`; keine Adress-/Attachment-Felder. Plan erlaubt keine frei ergänzten Felder.
- [x] Tests: verändertes Ziel/Zuordnung/Inhalt ändert Digest, JSON-Roundtrip hält ihn stabil; keine Anmeldung/HTTP-Aufrufe während build_plan und Plan-Laden.
- [x] Mit `uv run --frozen pytest tests/test_seed_plan.py -q` gezielt rot verifizieren.
- [x] Modelle, Funktionen und Konfiguration implementieren; Netzwerkgrenzen ausschließlich aus dem bestehenden KixSettings-Verhalten übernehmen, Zugang niemals daraus laden.
- [x] Dieselben Tests grün prüfen. `.env.seed` wird bereits durch `.env.*` ignoriert; `.kix-seed/` zusätzlich ignorieren und synthetische Beispielvariablen ergänzen.

## Task 2: Eng begrenzter Writer und lesende Prüfung

**Interfaces:**
- `SeedWriter(KixClient)`: erbt vorhandene Auth/Logout-/Transportgrenzen, ausschließlich im CLI importiert.
- `create_seed_ticket(item: SeedItem) -> int`: POST `tickets`, expected=201, JSON `{"Ticket": ...}`. Positive strikt ganzzahlige `TicketID` aus Antwort; sonst KixError.
- `find_seed_matches(item: SeedItem) -> list[TicketDetails]`: bestehende Suche nach Titelmarker, exakter Titelabgleich und begrenztes Nachladen. Bei übervoller oder unvollständig prüfbarer Ergebnismenge Abbruch.
- `verify_seed_ticket(ticket_id: int, item: SeedItem) -> bool`: Titel, Ticket-Zuordnungen und genau ein sichtbarer ungekürzter Artikel passen zum Plan; andernfalls kein Erfolgsnachweis.

- [x] HTTP-Mocktests zuerst: POST-Payload stimmt exakt, Auth/Logout bleiben erhalten; kein PATCH/PUT/DELETE auf Geschäftsobjekte.
- [x] Response-Vertrag aus offiziellem TicketCreate: positive top-level TicketID bei Object.Created; 201 mit fehlender/falscher ID, 400/403/500, Timeout, ungültiges JSON und Oversize testen.
- [x] Teilfehlerfall testen: Mock zeichnet Anlage auf und liefert anschließend Fehler; Writer sendet exakt einmal und behauptet keinen sicheren Nicht-Erfolg.
- [x] Rückprüfung mit Titelkollision, abweichenden Zuordnungen, null Feldern, fremdem Artikel, fehlendem Artikel und Trunkierung testen; nie bestehende Daten reparieren.
- [x] Rotlauf `uv run --frozen pytest tests/test_seed_writer.py -q`.
- [x] Festen Writer implementieren. Vorhandenes `request_json`/KixClient nicht zu einem Modell-zugänglichen HTTP-Client erweitern. Für POST-Endpunkt keine Retries hinzufügen.
- [x] Tests grün; API-Belege und beabsichtigte Schreibgrenze in AGENTS.md klar auf das CLI begrenzen.

## Task 3: Journal, Abbruch und Wiederaufnahme

**Interfaces:**
- `SeedJournal`: plan_digest, je ordinal Status `pending|confirmed`, optionale ticket_id. Kein Status "fehlgeschlagen, daher gefahrlos wiederholbar".
- `locked_journal(directory: Path, plan: SeedPlan)`: Kontextmanager mit lokalem exklusivem Lock.
- `save_journal(path: Path, journal: SeedJournal) -> None`: atomar im gleichen Verzeichnis, Dateirechte 0600, Verzeichnis 0700, fsync vor Replace.
- `apply_plan(plan: SeedPlan, writer: SeedWriter, journal_dir: Path) -> SeedResult`: seriell, Abbruch beim ersten Fehler; meldet confirmed/uncertain/skipped IDs ohne Rohantworten.

- [x] Tests zuerst: Lock blockiert zweiten Apply; Plan-/Journal-Digestabweichung verhindert Schreiben; symlinkte Dateien/Verzeichnisse und inkompatible Ordinals werden abgewiesen.
- [x] Ablauf testen: Vor POST dauerhaft pending; nach POST-ID dauerhaft confirmed und Rückprüfung. Fehler beim Journalschreiben vor POST verhindert die Anfrage.
- [x] Prozessabbruch/Timeout nach möglicher Anlage: pending bleibt; Folgelauf sucht nur lesend. Genau ein zum Plan passender Treffer kann bestätigt werden; null/mehrere/unpassende Treffer bleiben unklar und blockieren alle weiteren Anlagen.
- [x] Vorhandener Titel ohne bestätigtes Journal: abbrechen, nicht ungeprüft übernehmen. Bereits bestätigte IDs vor Überspringen lesend prüfen.
- [x] Nach Fehler in Ticket 2: Ticket 1 bestätigt, Ticket 2 unklar, Ticket 3 nicht gesendet; keine Rücknahme, Löschung oder Änderung.
- [x] Rotlauf `uv run --frozen pytest tests/test_seed_journal.py -q`.
- [x] Journal/Runner implementieren, garantiertes Lock-Freigeben im Kontextmanager und redigierte I/O-Fehler.
- [x] Tests grün. Verteilte Idempotenz bleibt ausdrücklich unbelegt; parallele Läufe von verschiedenen Rechnern werden nicht als sicher beworben.

## Task 4: CLI, Dokumentation und Abnahme

**Interfaces:**
- Entrypoint `kix-seed = kix_mcp_server.seed.cli:main` neben unverändertem kix-mcp-server.
- `kix-seed plan --run-id ... --target-url ... --writer-login ... --count 3 --queue-id ... --state-id ... --priority-id ... --type-id ... --channel-id ... --sender-type-id ... --output <file>`.
- `kix-seed apply --plan <file> --target-url <url> --approve-sha256 <digest> --journal-dir <dir>`.
- `main(argv: list[str] | None = None) -> int`: 0=erfolgreiche Offline-Planung/Apply, 2=Argument-/Planfehler vor Netz, 1=API/I/O/unklarer Ausgang. Passwörter nie als CLI-Argument.

- [x] Subprozess-Tests zuerst: Hilfe/Plan/ungültiges Apply ohne Auth und Netz; fehlende Writer-Konfiguration, falscher Host/Login/Digest, Symlinks und unbekannte Flags scheitern vor Anmeldung.
- [x] Plan-Datei nicht überschreiben; vorhandene Datei erfordert neuen Dateinamen. Vorschau zeigt Ticket-/Artikelmenge, Ziel, Zuordnungen und Digest, keine Credentials.
- [x] Mock-Apply prüft den vollständigen Ablauf; CLI-Darstellung enthält nur Status/Ordinal/IDs und keine Secrets oder fremden Inhalte.
- [x] Echtes STDIO prüft weiterhin exakt die sieben Lesewerkzeuge; CLI-Import registriert keine Schreibtools, Diagnostik lädt keine Seed-Konfiguration.
- [x] Rotlauf `uv run --frozen pytest tests/test_seed_cli.py -q`.
- [x] CLI, Entrypoint, uv.lock und Version 0.6.0 implementieren; Dokumentation mit Beispielen, Sideeffect-Grenzen, Teilzuständen und fehlendem Live-Nachweis ergänzen.
- [x] Gesamte Prüfung: `uv sync --locked`, Ruff check, Ruff format --check, `uv run --frozen pytest --cov`, `uv build`. Falls Netz eingeschränkt ist, vorhandenen Cache mit --offline verwenden und ehrlich berichten.
- [x] Unabhängiger Code-Review des Gesamtstands, wichtige Befunde beheben und erneut prüfen.
- [x] Konkrete Offline-Pilotvorschau erzeugen, sobald verifizierte Zuordnungswerte und Writer-Login vorliegen. Kein Passwort im Plan.
- [x] Live-Apply erst nach dokumentierter Prüfung der Mail-/Job-Grenze und lokalem Schreibzugang; exakt den geprüften 3-Ticket-Plan anwenden, Ergebnis lesen und dokumentieren.

## Live-Grenze und Ausführung

Die fehlenden IDs, der separate Schreibzugang und der Nachweis über Nebenwirkungen werden
nur für den letzten Live-Schritt benötigt. Bis dahin wird mit synthetischen Werten und Mocks
entwickelt. Es wird kein Schreibkonto automatisch erstellt oder das Lesekonto erweitert.

Empfohlen: direkte Umsetzung der vier aufeinander aufbauenden Aufgaben in diesem Chat,
anschließend unabhängige Prüfung des Gesamtstands. Kein separates Implementierungsteam nötig.
Commit/Push von 0.6 benötigen einen weiteren ausdrücklichen Auftrag.

## Selbstprüfung des Plans

Entwurfsziele, Sicherheitsgrenzen und fünf Review-Fälle sind Aufgaben zugeordnet; keine
unbelegten Lösch-/Update-/Rückdatieroperationen. Alle aufgabenübergreifenden Schnittstellen
sind oben festgelegt. Der Plan belegt noch keine Live-Nebenwirkungsfreiheit; dies bleibt eine
explizite Voraussetzung des letzten Schrittes, nicht eine behauptete Eigenschaft des Generators.


## Ausführungsstand

Lokale Implementierung und unabhängige Nachprüfung abgeschlossen: 291 Tests, 100 % Coverage,
Ruff/Format/Build erfolgreich. Live-Pilot und dessen echte Vorschau bleiben bis zu den
konkreten Voraussetzungen offen. Keine Commits/Pushes oder Live-Schreiboperationen ausgeführt.
Entscheidung zur Umsetzung: Zusätzlich zur Digestfreigabe verlangt Apply ein gebundenes
SafetyReview-Dokument mit konkreten Betreiber-Nachweisen; dies ist keine automatisierte
Isolationsprüfung. Journal wird vor Anmeldung geprüft/gesperrt; der Runner nutzt denselben
bereits gehaltenen Lock. Details der Abnahme in docs/integration-validation.md.


Nachtrag Live-Pilot: Voraussetzungen mit dem Nutzer geprüft; drei Tickets mit je einem
internen Artikel angelegt, gleicher Plan/Journal anschließend nur lesend geprüft/übersprungen.
MCP-Rückprüfung erfolgreich. KIX-Besitzer-Reset wegen minimaler Rechte dokumentiert, keine
Rechte erweitert. Keine Hochskalierung oder Commit/Push ausgeführt.
