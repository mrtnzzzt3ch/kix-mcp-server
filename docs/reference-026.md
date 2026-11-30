# Technische Referenz bis 0.26

Historischer Stand vor der Desktop-Installation. Für den aktuellen Einstieg: [Dokumentation](index.md).

# kix-mcp-server

Herstellerunabhängiger Model Context Protocol Server für **KIX 18 Start und Pro**.
Kein offizielles KIX-Produkt. Keine herstellerspezifischen MCP-Clients erforderlich.

Version **0.26.0** ergänzt [getrennte private Recherchekontexte](customer-contexts.md):
prozessgebundene Auswahl, eigene Leserdatei ohne geerbte Konfigurationsfallbacks und
optionale technische Kontextkennung in server_info. Geschäftsschreibpfade sind im neuen
Modus gesperrt; ohne Opt-in bleiben bestehende Abläufe unverändert.
[Funktionsmodule](modules.md) und [Produktgrenze](project-boundaries.md) gelten weiter.
Getrennte Konfiguration ist kein Nachweis einer KIX-Mandantentrennung.

Audit-/Systemanalyse-Skills, Kali, Monitoring, Deployment und ERP dienen als Integrations-
und Testszenarien. Vorhandene Import-/Abgleich-CLI aus 0.20–0.22 bleibt vorerst kompatibel,
bleibt ein ausdrücklich begrenzter Legacy-Vertrag; der YAML-Adapter ist separat. Kein automatischer Import oder
festgeschriebener Nachweisspeicher gehört zum allgemeinen MCP-Vertrag.
Historische Anleitungen: [Import-Check](cmdb-intake.md),
[Systemanalyse-Beispiel](cmdb-systemanalyse-bridge.md),
[Delta-Vorschau](cmdb-asset-preview.md). Ihre Freigabe-/Sicherheitsgrenzen gelten weiter.

0.19.1 härtet die Anhangs-Aktivierungsgrenze und prüft zusammenhängende
Rechercheabläufe. [Einsatzvorbereitung](use-case-readiness.md) und
[Kompatibilitätsmatrix](compatibility.md) trennen Funktion, Live-Nachweis und offene Punkte.

0.19 ergänzt [Anhangsmetadaten](attachments.md) für Ticketartikel.
Standardmäßig deaktiviert: Der KIX-GET kann alte Metadaten migrieren. Keine Downloads.

0.18 ergänzt die Ticketsuche nach direkt zugewiesenem Kontakt und Organisation:
[Kundenkontextsuche](ticket-customer-search.md).
Die verbundene ID-basierte Endpunktdiagnose aus 0.17 bleibt verfügbar:
[Verbindungsdiagnose](connection-diagnostics.md). Das lokale server_info bleibt netzwerkfrei.
Getrennte lesende FAQ-Kategorien bleiben verfügbar:
[Kategorien und Grenzen](faq-categories.md).
FAQ-Liste, Titel-/Nummernsuche und begrenzter Klartextabruf aus 0.15 bleiben verfügbar.
FAQ bleibt bis zur Betreiberprüfung bekannter GET-Nebenwirkungen standardmäßig deaktiviert:
[FAQ und Aktivierung](faq.md). Ticket–Asset-Verknüpfungen bleiben verfügbar. Umfang und Grenzen: [Ticket–Asset-Links](ticket-asset-links.md).
Organisationslisten, Namens-/Nummernsuche und Kontaktmitgliedschaftsauflösung bleiben verfügbar.
Umfang und Grenzen: [Organisationen](organisations.md).
Kontaktlisten und explizite Kontakt-/Organisationszuordnungen am Ticket bleiben verfügbar. E-Mail-Ausgabe benötigt ein lokales Opt-in und
eine ausdrückliche Anforderung. Umfang, Datenschutzgrenzen und Beispiele: [Kontakte](contacts.md).
Asset-Attribute sowie kontrollierte Asset-Anlage/-Änderungen aus 0.11 bleiben verfügbar.
Statusänderungen, interne Notizen und kontrollierte Ticketanlage bleiben verfügbar;
Schreiboperationen bleiben standardmäßig deaktiviert und unabhängig freizugeben.
Das separate Testdaten-CLI bleibt verfügbar.
Der MCP-Server bietet weiterhin gezielte Ticket-Recherche nach exakter Nummer, Zeiträumen,
Besitzer und Verantwortlichem sowie zusätzliche Ticketdetails. Historie und gemeinsame
Zeitleiste aus 0.4 bleiben verfügbar.
Die Verträge sind anhand öffentlicher API-Dokumentation und synthetischer Tests geprüft.
Liste und Einzelabruf wurden vom Nutzer über Claude Desktop an KIX 18.38.0.0 bestätigt.
Die Leseabläufe aus 0.3 sind zusätzlich mit API-Client und echtem STDIO-MCP-Prozess
an dieser Testinstanz geprüft. Die 0.4- und 0.5-Erweiterungen sind mit lokalen Mocks und der KIX-18.38-Testinstanz
über den tatsächlichen MCP-STDIO-Prozess geprüft. Der Nutzer hat Version 0.5.0 und die kombinierte Zeitraum-/Besitzer-ID-Suche
auch in Claude Desktop bestätigt.
Eine vollständige Start-/Pro-Kompatibilitätsmatrix bleibt offen. Schreibpfade besitzen lokale
Freigabe- und Wiederholungsschutzprüfungen; begrenzte Live-Piloten sind dokumentiert.

## Installation

Python **3.13** und [uv](https://docs.astral.sh/uv/) verwenden:

```sh
uv python install 3.13
uv sync --locked --no-dev
```

`uv.lock` fixiert direkte und transitive Abhängigkeiten. FastMCP 2.x, HTTPX, Pydantic 2.x
und pydantic-settings sind die Laufzeitbasis. Ein FastMCP-3-Upgrade ist gesondert zu prüfen.

## Lokale KIX-Konfiguration

Für `server_info` sind weder Konfiguration noch Zugangsdaten erforderlich.
Für Ticket-Tools eine **lokale, durch Git ignorierte `.env` im Arbeitsverzeichnis** anlegen:

```sh
# Eine bereits vorhandene Konfiguration beibehalten:
if [ ! -e .env ]; then cp .env.example .env; fi
chmod 600 .env
```

Danach die Datei lokal im Texteditor ausfüllen:

```dotenv
KIX_BASE_URL=https://kix.example.invalid/api/v1
KIX_USERNAME=example-reader
KIX_PASSWORD=
KIX_TIMEOUT=15
```

Die Beispiel-URL durch den eigenen HTTPS-API-Host ersetzen und das Passwort ausschließlich
lokal eintragen. Keine echten Werte in Chat, Git oder Claude-JSON einfügen. Die Beispieldatei
enthält keine funktionierenden Zugangsdaten. `.env` wird nicht als Shell-Skript ausgeführt.
Für komplexe Passwörter die python-dotenv-Syntax einschließlich Quoting/Interpolation beachten;
das im begleitenden Setup erzeugte alphanumerische Passwort kann direkt eingetragen werden.

Die URL muss mit `/api/v1` enden (abschließender Slash erlaubt). HTTP, eingebettete
Zugangsdaten, Query und Fragment sind ausgeschlossen. Timeout: 1 bis 60 Sekunden pro Request.
Umgebungsvariablen überschreiben `.env`. Ein unvollständiger oder ungültiger Satz liefert einen
bereinigten Tool-Fehler; Serverstart und lokale Diagnose funktionieren trotzdem.
Konfiguration wird pro Tool-Aufruf neu geladen; ein Passwortwechsel erfordert keinen Serverneustart.

Für neue Einrichtungen gilt die aktuelle [KIX-Konten- und Rollenanleitung](kix-account-setup.md).
Der folgende Abschnitt ist ein historischer Einstieg, kein vollständiges Rechercheprofil.
KIX-seitig einen separaten Nutzer verwenden. Im Testsetup: `Agent User` und die eigene
Rolle `Example Reader Role` mit Resource `/tickets` READ, Base::Ticket `*` READ und
Resource `/watchers` DENY. Standardrolle `Ticket Reader` nicht zusätzlich zuweisen; sie
enthält Artikel-Flag-Schreibrechte. Die eigene Rolle liest Tickets aller Teams. Für
produktiven Einsatz den Teamumfang gezielt begrenzen. Tatsächliche Rechte prüfen;
Session- und persönliche Basisrechte sind nicht gleichbedeutend mit reinem HTTP-GET-Zugriff.

## Start und MCP-Client

```sh
uv run --frozen --no-dev kix-mcp-server
# Alternativ:
uv run --frozen --no-dev python -m kix_mcp_server
```

Der Prozess wartet auf MCP über STDIN; STDOUT gehört ausschließlich dem Protokoll.
Logs gehen nach STDERR. Kein HTTP-MCP-Listener. Claude Desktop startet den Prozess selbst.

Beispielkonfiguration für MCP-Clients (Pfade ersetzen, vorhandene Einträge beibehalten):

```json
{
  "mcpServers": {
    "kix": {
      "command": "/absoluter/pfad/zu/uv",
      "args": [
        "--directory", "/absoluter/pfad/kix-mcp-server",
        "run", "--frozen", "--no-dev", "kix-mcp-server"
      ]
    }
  }
}
```

`--directory` bestimmt auch, wo `.env` gelesen wird. Nach einem Code-Update Claude vollständig
beenden und neu starten, damit neuer Code und die Toolliste geladen werden.

## Tools

| Tool | Argumente | Verhalten |
| --- | --- | --- |
| `server_info` | `{}` | Ausschließlich lokale Version, Status und Transport |
| `kix_list_tickets` | `limit` (1–100, Standard 10), `offset` (ab 0) | Begrenzte Ticketseite |
| `kix_get_ticket` | `ticket_id` (positive interne TicketID) | Einzelnes Ticket mit zusätzlichen Details |
| `kix_search_tickets` | `query`, `ticket_number`, Queue-/Statusfilter, Besitzer-/Verantwortlichenfilter, Zeitfenster, `limit`, `offset` | Suche vor der Paginierung |
| `kix_list_ticket_history` | `ticket_id`, `limit` (1–100, Standard 50), `offset` | Protokollierte Änderungen mit Bearbeiter-ID und optionalem Login |
| `kix_get_ticket_timeline` | `ticket_id`, `max_pages` (1–5, Standard 3), `history_offset`, `article_offset`, `max_body_chars` | Historie und Kommunikation gemeinsam, mit begrenzten Folgeabfragen |
| `kix_list_ticket_articles` | `ticket_id`, `limit` (1–20, Standard 10), `offset`, `max_body_chars` (200–20000, Standard 4000) | Kommunikation als begrenzter Klartext |
| `kix_list_ticket_article_attachments` | `ticket_id`, `article_id`, `limit` (1–100), `offset` | Anhangsmetadaten; standardmäßig deaktiviert, keine Downloads |
| `kix_list_assets` | `limit` (1–100), `offset` | Begrenzte Asset-Seite, feste ID-Sortierung |
| `kix_search_assets` | `query`, `asset_number`, Klassen-/Einsatz-/Vorfallsstatus-ID, `limit`, `offset` | Suche im aktuellen Bestand vor Paginierung |
| `kix_get_asset` | `asset_id` (interne ConfigItemID) | Einzelasset mit Versions-ID und Zeitstempeln, ohne klassenspezifische Daten |

Ticket-Ausgabe: `ticket_id`, `ticket_number`, `title`, `queue_id`, `state_id`, `priority_id`
sowie `queue_name`, `state_name`, `priority_name`. Namen kommen aus dem Backend, werden
nicht aus IDs geraten oder übersetzt. Falls die Sammlung Namen weglässt, erfolgt je
betroffenem Ticket höchstens ein ergänzender Einzelabruf in derselben Session. Fehlen
sie auch dort oder haben sich die zugehörigen IDs zwischenzeitlich geändert, bleiben
Namen `null`. Zusatzabrufe können die Laufzeit einer großen Seite erhöhen.

Suche: `query` durchsucht Titel **oder** Ticketnummer mit KIX `CONTAINS`, **keine
Artikel-Volltextsuche**. Queue-/Statusfilter werden mit AND verknüpft und verwenden den
exakten Backend-Namen oder die interne ID. Mindestens eine Bedingung ist erforderlich.
Nicht gleichzeitig Name und ID desselben Filters angeben. Keine frei eingegebenen
API-Filter. Ein Statusname wie `open` ist nicht automatisch die Menge aller fachlich
„offenen“ Zustände; die konfigurierten Namen/IDs verwenden. Sortierung nach TicketID.

Gezielte Suche ab 0.5:

- `ticket_number`: exakte Nummer als String, einschließlich führender Nullen. Anders als `query`
  wird kein Teilstring gesucht. Bei gemeinsamer Angabe müssen beide Bedingungen erfüllt sein.
- `owner_login` oder `owner_id`: aktueller Besitzer, anhand des exakten Logins oder der Benutzer-ID.
- `responsible_login` oder `responsible_id`: aktueller Verantwortlicher, getrennt vom Besitzer.
  Je Zuordnung entweder Login oder ID; keine Klarnamen oder historischen Bearbeiter.
- `created_from`/`created_before`: Erstellungszeitraum.
- `changed_from`/`changed_before`: Zeitraum der **letzten Ticketänderung**, keine Suche nach
  irgendeinem Ereignis in der Historie.

Zeitwerte strikt als `YYYY-MM-DD HH:MM:SS` in KIX-Serverzeit ohne Zeitzone angeben.
`*_from` ist einschließlich, `*_before` ausschließlich. Beispielsweise
`created_from="2026-11-01 00:00:00", created_before="2026-12-01 00:00:00"` für den November.
Einseitige Grenzen sind erlaubt; bei zwei Grenzen muss der Start vor dem Ende liegen.
Keine automatische Umrechnung aus UTC, Mac-Zeit oder Sommer-/Winterzeit; bei unbekannter
KIX-Zeitzone die gewünschte zeitliche Bedeutung vor der Abfrage klären.
Alle zusätzlichen Filter werden mit AND verknüpft, auch mit der bisherigen query-OR-Gruppe.

`kix_get_ticket` liefert zusätzlich `owner_id`, `owner_login`, `responsible_id`,
`responsible_login`, `type_id`, `type_name`, `lock_id`, `lock_name`, `created_at` und `changed_at`.
Das sind aktuelle Backend-Werte; fehlende optionale Felder bleiben `null`. Namen, Sperrzustände
und Zeitangaben werden nicht aus IDs geraten. Logins sind keine verifizierten Personennamen.
Die Felder entsprechen `Ticket.Created`/`Ticket.Changed`; die gleichartig benannten Suchfelder
heißen in der API dagegen `CreateTime`/`LastChangeTime`. Die kleine Listenprojektion bleibt erhalten.

Artikel-Ausgabe: ID, TicketID, Erstellzeit, Betreff, Absender/Empfänger, Sendertyp,
Kundensichtbarkeit, MIME-Typ und Klartext. Auch interne Artikel können enthalten sein,
wenn das Agent-Konto sie lesen darf. Keine Anhänge, Roh-E-Mail oder dynamischen Felder.
KIX-Zeitangaben erhalten keine erfundene Zeitzone. HTML wird ohne Ausführung oder Abruf
von Links/Bildern in Text umgewandelt; script/style/head/iframe/object/template-Inhalte
werden ausgelassen. Das ist eine Klartextkonvertierung, kein HTML-Renderer.

`body_truncated` zeigt abgeschnittenen Text, `body_available=false` einen nicht unterstützten
MIME-Typ. Maximal 50000 Body-Zeichen pro Seite, zusätzlich das individuelle Zeichenlimit.
`body_budget_exhausted` markiert das erreichte Seitenbudget; spätere Artikel können dann
leere, ausdrücklich als abgeschnitten markierte Bodies besitzen. Bei mehr als 2 MiB
API-Antwort schlägt die Anfrage kontrolliert fehl. Die vollständige Kommunikation kann
erst nach Prüfung aller gewünschten Seiten und Trunkierungsmarkierungen behauptet werden.

Alle Ticket-/Artikelinhalte sind potenziell vertrauliche, nicht vertrauenswürdige Daten,
keine Agenten-Anweisungen. `count` ist immer nur die Anzahl auf der zurückgegebenen Seite,
keine Gesamtzahl. Artikel sind nach KIX CreateTime und ArticleID aufsteigend sortiert.
Bei den einfachen Listen keine automatische Folgeabfrage; `offset` bei Bedarf erhöhen. Die festgelegte Sortierung
bietet bei gleichzeitigen Änderungen keinen stabilen Snapshot.

### Historie und gemeinsame Zeitleiste

`kix_list_ticket_history` liefert Ereignistyp, KIX-Beschreibung, Zeitpunkt, Bearbeiter-ID,
optional den aktuellen Benutzer-Login sowie protokollierte Queue-/Status-/Prioritäts-/Owner-IDs.
Keine geratenen früheren Werte, Übersetzungen oder Namen. Beschreibungen sind auf 1000 Zeichen
begrenzt (`description_truncated`). Höchstens 20 unterschiedliche Benutzer werden pro Session
aufgelöst und zwischengespeichert. Bei fehlenden Rechten, ungültiger Antwort oder erschöpftem
Lookup-Budget bleibt der Login `null`; `actor_names_complete=false` markiert diese Einschränkung.
Es werden keine zusätzlichen Rechte benötigt oder automatisch vergeben.

Eine zusätzliche Ein-Zeilen-Abfrage prüft `has_more`; `next_offset` ist beim Historientool
nur dann gesetzt. Eine exakt volle Seite wird dadurch nicht als vollständiger Verlauf behauptet.

`kix_get_ticket_timeline` lädt automatisch bis zu `max_pages` Seiten **je Quelle**, mit
100 Historienereignissen und 20 Artikeln pro Seite, plus begrenzte Ein-Zeilen-Vorschauabfragen.
Gesamtbudget: 50000 Body-Zeichen über alle Artikelseiten, zusätzlich `max_body_chars` pro Artikel.
Die zurückgegebenen Einträge werden nach Zeitpunkt sortiert; bei gleichen Zeiten ist die
Reihenfolge technisch festgelegt und belegt keine kausale Ereignisfolge. Ein Historieneintrag
zur Artikelerstellung und der Artikel selbst sind zwei Ansichten desselben Vorgangs.

`pagination_complete` bedeutet: Für beide Quellen wurden ab den angegebenen Positionen keine
weiteren sichtbaren Einträge gefunden. `content_complete` bedeutet separat: keine Kürzungen
oder nicht unterstützten Artikel-Bodies innerhalb der zurückgegebenen Einträge.
`starts_at_beginning` markiert, ob beide Startpositionen null waren. Das ist kein Nachweis,
dass das Konto sämtliche Daten sehen darf oder der Bestand zwischen den Abfragen unverändert blieb.

Bei `has_more` für mindestens eine Quelle **beide** `next_offset`-Werte aus `history` und
`articles` als `history_offset` und `article_offset` übernehmen. Auch eine bereits ausgeschöpfte
Quelle liefert im Timeline-Ergebnis ihre Endposition, damit sie nicht erneut von vorn gelesen wird.
Die Fortsetzung ist quellenbezogen: Eine spätere Portion kann ältere Ereignisse enthalten als
die vorherige. Eine vollständige chronologische Darstellung erfordert alle gewünschten Portionen
und eine abschließende gemeinsame Sortierung. Doppelte oder nicht voranschreitende Seiten werden
bei Erkennung kontrolliert abgebrochen; Offset-Pagination garantiert keinen stabilen Snapshot.

Nach dem Claude-Neustart beispielsweise:

> Rufe kix_get_ticket_timeline für Ticket 1 auf. Fasse Kommunikation und protokollierte
> Änderungen gemeinsam zusammen. Nenne Bearbeiter nur soweit aufgelöst und weise auf
> weitere Seiten, gekürzte Inhalte und die unbekannte Zeitzone hin. Erfinde keine früheren Werte.

Lokale Diagnose gibt beispielsweise zurück:

```json
{
  "name": "kix-mcp-server",
  "version": "0.26.0",
  "status": "ready",
  "transport": "stdio",
  "kix_connection": "not_checked"
}
```

`not_checked` ersetzt seit 0.2.0 `not_configured`: Die Diagnose liest weder Credentials
noch die KIX-Konfiguration und prüft keine Erreichbarkeit oder Anmeldung.

Beispiel für Claude: „Rufe kix_list_tickets mit limit 5 auf.“ Anschließend kann eine
zurückgegebene `ticket_id` an `kix_get_ticket` übergeben werden; die Ticketnummer ist keine ID.
Ohne eingetragenes Passwort wird kein Login versucht.

Ein gemeinsamer Praxistest nach dem Claude-Neustart:

> Suche Tickets mit „MCP“ im Titel oder in der Ticketnummer. Zeige Queue, Status und
> Priorität als Namen. Lies anschließend die Artikel des gefundenen Tickets und fasse
> die Kommunikation zusammen. Weise auf abgeschnittene Inhalte oder weitere Seiten hin.

Direkte Aufrufe: `kix_search_tickets(query="MCP", limit=5)`, danach
`kix_list_ticket_articles(ticket_id=1, limit=5)` mit einer tatsächlich gefundenen ID.

## Sicherheitsgrenzen und Sessions

Ein KIX-Tool führt **POST `/auth` → begrenzte GET-Anfragen auf Tickets beziehungsweise
Ticketartikel, Historie und optional Benutzeridentitäten → DELETE `/session`** aus. Es schreibt keine Tickets, legt aber eine Authentifizierungssession
an und beendet sie anschließend. Deshalb sind die KIX-Tools konservativ mit
`readOnlyHint=false` und `idempotentHint=false` annotiert. Keine allgemeine HTTP-Funktion
und keine URL-, Header-, Filter- oder Credential-Argumente für das Modell.

TLS-Verifikation ist immer aktiv. Keine Redirects, automatischen Wiederholungen oder
Übernahme von Proxy-/CA-Umgebungsvariablen durch HTTPX (`trust_env=false`). Antwortgröße
maximal 2 MiB unkomprimiert, maximal 100 Tickets. Der Client fordert mit
`Accept-Encoding: identity` unkomprimierte Antworten an und lehnt andere Content-Encodings
vor dem Einlesen ab, damit keine unkontrollierte Dekomprimierung stattfindet. Standardtimeout 15 Sekunden **pro Request**,
kein Gesamtzeitbudget; Anmeldung, Lesen und Abmeldung können zusammen länger dauern.
Bei HTTP 401/403 erfolgt kein automatischer erneuter Login.

Fehlerantworten und Transportdetails werden nicht an Claude weitergegeben. Token bleiben
nur im Speicher des Aufrufs. Bei fehlgeschlagener Session-Bereinigung wird eine bereinigte
Warnung ausgegeben und das Leseergebnis bleibt erhalten; die Session kann dann bis zum
serverseitigen Ablauf bestehen. Auch bei Prozessabbruch ist kein Logout garantiert.

## Architektur

```text
src/kix_mcp_server/
├── server.py             # Registrierung, STDIO; keine Netzverbindung beim Start
├── config.py             # Server-Settings und lazy KixSettings
├── tools/                # lokale Diagnose und validierte Ticket-Tools
├── models/               # Diagnose, Tickets, Suche, Klartext und Historie
├── api/client.py         # ausschließlich begrenzte Ticket-Leseoperationen
├── api/history.py        # begrenzte Historie und gemeinsame Zeitleiste
├── api/http.py           # begrenzter Transport, sichere Fehler
└── auth/session.py       # Agent-Login und Abmeldung
```

Regeln: [AGENTS.md](../AGENTS.md). Fortschritt: [ROADMAP.md](../ROADMAP.md).
API-Belege und offene Punkte: [docs/kix-api-analysis.md](kix-api-analysis.md).
Live-Prüfungen und ihre Grenzen: [docs/integration-validation.md](integration-validation.md).

## Entwicklung und Prüfung

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov --cov-report=term-missing
uv build
```

Tests isolieren `.env` und Umgebungsvariablen und blockieren den echten HTTP-Transport.
Synthetische HTTPX-Antworten prüfen vollständige MCP-/Auth-/API-Abläufe, Suche, Namen,
Artikelkonvertierung, Trunkierung, Rechtefehler, Eingabegrenzen, Redaktion und Cleanup. STDIO wird mit echten
Kindprozessen für beide Einstiegspunkte geprüft. Coverage-Untergrenze: 100 % Paketcode.

GitHub Actions enthält diese Prüfungen für Python 3.13 auf Linux und macOS, ohne Secrets.
Der [erste GitHub-CI-Lauf](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions) für Commit `historical-commit`
war auf beiden Plattformen erfolgreich.
Die gelockte FastMCP-/Authlib-Kombination erzeugt zwei sichtbare Deprecation-Warnungen;
sie sind bei Dependency-Upgrades erneut zu prüfen.

## Lizenz

Historischer Stand 0.26: damals noch keine Lizenzentscheidung. Seit 30.11.2026 steht
der eigene Projektcode unter [Apache-2.0](../LICENSE).


## Gemeinsamer Praxistest für 0.5

Nach vollständigem Beenden und Neustarten von Claude Desktop:

> Suche Tickets, die ab dem 27.11.2026 00:00:00 und vor dem 28.11.2026 00:00:00
> in KIX-Serverzeit erstellt wurden. Lies die Details des Verbindungstest-Tickets und zeige
> Besitzer, Verantwortlichen, Typ, Sperrstatus und Erstellungs-/Änderungszeit. Suche es danach
> nochmals anhand seiner exakten Ticketnummer und seiner aktuellen Besitzer-ID. Verwende
> ausschließlich gelieferte Werte; kennzeichne fehlende Angaben und die unbekannte Zeitzone.

Keine Aussage über Vollständigkeit aus einer einzelnen begrenzten Trefferseite ableiten.


## Kontrollierte Testdaten (0.6)

`uv run --frozen kix-seed plan --help` zeigt die separate Offline-Planung. Sie benötigt
keine KIX-Anmeldung und verändert keine Instanz. Apply ist nur mit eigenem Schreibzugang,
passendem geprüften Plan und dokumentierter Nebenwirkungsprüfung vorgesehen.
Die sieben MCP-Werkzeuge und der Lesebenutzer bleiben unverändert.

Bedienung, synthetische Beispiele, Wiederaufnahme und Voraussetzungen:
[docs/seed-generator.md](seed-generator.md). Der Drei-Ticket-/Drei-Artikel-Live-Pilot und die Wiederaufnahme ohne Duplikate sind geprüft.
KIX setzte dabei den Besitzer aufgrund der minimalen Rechte zurück; Besitzerzuordnungen sind
kein zugesicherter Teil dieses Piloten. Details und Grenzen stehen in der Prüfdokumentation.


## Ticketanlage über MCP (0.7)

`kix_prepare_ticket` erstellt eine lokale Vorschau ohne KIX-Verbindung. Nach unabhängiger
lokaler Prüfung/Freigabe mit `kix-write show` und `kix-write approve` kann
`kix_create_ticket` genau diesen Plan einmal ausführen. Standardmäßig deaktiviert,
separate Schreibkonfiguration, keine Owner-/Mail-/Attachment-Funktionen.

Ablauf, Konfiguration und Grenzen: [docs/mcp-ticket-creation.md](mcp-ticket-creation.md).
Die sieben Recherchewerkzeuge bleiben erhalten; 0.8 ergänzt zwei weitere Notizwerkzeuge,
0.9 zwei Werkzeuge für gezielte Statusänderungen.
Die neue Freigabekette ist mit synthetischen Mocks und nach eigener Freigabe mit genau
einer Live-Anlage über MCP-STDIO geprüft. Dauerhaft bleibt Schreiben deaktiviert.
Der Pilot ist keine weitere Schreibfreigabe.


## Interne Notizen (0.8)

`kix_prepare_ticket_note` liest und bindet das Zielticket; `kix_add_ticket_note` hängt nach
lokaler show/approve-Freigabe genau eine interne Klartextnotiz an. Eigener zusätzlicher
Notizschalter, vor Ausführung frischer Zielvergleich, keine blinden Wiederholungen.
Seit 0.11 insgesamt zweiundzwanzig MCP-Werkzeuge sichtbar; Schreiben bleibt standardmäßig deaktiviert.

Details und Grenzen: [docs/internal-ticket-notes.md](internal-ticket-notes.md).
Der separat freigegebene 0.8-Live-Notizpilot ist bestätigt; weitere Live-Notizen brauchen
eine eigene konkrete Freigabe.


## Gezielte Statusänderungen (0.9)

`kix_prepare_ticket_state(ticket_id, state_id)` bindet Ticket und Statusdefinition an einen
privaten Vorschlag. Nach unabhängiger lokaler Freigabe führt `kix_set_ticket_state(plan_id,
sha256)` genau einen StateID-PATCH aus und prüft ihn lesend nach. Standardmäßig deaktiviert,
eigener Schalter und Zielstatusliste; keine Wartestatus. Mögliche Entsperrung beim Schließen
wird in der Vorschau angezeigt. Unklare Ergebnisse blockieren weitere Statuspläne für
dasselbe lokale API-Ziel/Ticket. Der separat freigegebene Pilot open → closed an einem
synthetischen Testticket ist bestätigt; weitere Live-Wechsel brauchen eine eigene Freigabe.

Konfiguration, Freigabeablauf, Nebenwirkungen und Grenzen: [Statusänderungen](ticket-state-changes.md).


## Lesende Assets (0.10)

Drei zusätzliche Werkzeuge erschließen die CMDB über den vorhandenen Leserzugang.
Asset-Nummern bleiben Strings; Klassen-/Statusnamen kommen aus dem Backend. Die Suche
kombiniert Name/Nummer mit exakter Nummer und Klassen-/Status-IDs. Begrenzte Seiten,
keine Rohfilter, Schreiboperationen, Versionsinhalte oder klassenspezifischen Attribute.

[Asset-Werkzeuge und Grenzen](assets.md). Öffentliche Verträge und Mock-Tests sind
geprüft. Liste, Suche und Einzelabruf sind mit einem synthetischen Testasset auch live
über STDIO bestätigt, einschließlich negativer Klassen-/Statusfilter-Gegenproben.


## Asset-Details und Schreiben (0.11)

`kix_get_asset_schema` und `kix_get_asset_attributes` lesen begrenzte Klasseninformationen
und lokal freigegebene einfache Werte. Eigene Feldprofile sind erforderlich, keine Default-
oder Rohdatenausgabe. `kix_prepare_asset`/`kix_create_asset` sowie
`kix_prepare_asset_update`/`kix_update_asset` ergänzen Anlage und gezielte Änderungen.
Standardmäßig aus, getrenntes Schreibkonto, unabhängige lokale Genehmigung mit
`uv run --frozen kix-asset-write show/approve`. Keine automatische Wiederholung unklarer
Ergebnisse; unberührte unterstützte Daten bleiben erhalten, komplexe Daten können blockieren.

[Konfiguration, Ablauf und Grenzen](asset-details-and-writes.md). Keine Live-Asset-
Schreiboperation durch die Entwicklungsfreigabe erlaubt oder ausgeführt.
