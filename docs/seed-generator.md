# Testdatengenerator 0.6

`kix-seed` ist ein separater lokaler Befehl, kein schreibendes MCP-Werkzeug.
Der normale MCP-Prozess und sein Lesekonto bleiben unverändert. Der Generator ist lokal
und mit Mocks geprüft; drei Ticketanlagen mit je einer internen Notiz wurden anschließend an KIX 18.38 bestätigt.

## Was offline möglich ist

Nach `uv sync --locked` kann eine Vorschau ohne Login, Credentials oder Netzwerk entstehen.
Folgendes Beispiel enthält ausschließlich **synthetische Beispiel-IDs**. Es ist kein geprüfter
Plan für die echte Instanz und darf nicht als solche Freigabe angewendet werden:

```sh
uv run --frozen kix-seed plan \
  --run-id example \
  --target-url https://kix.example.invalid/api/v1 \
  --writer-login seed-example \
  --count 3 \
  --queue-id 1 --state-id 2 --priority-id 3 --type-id 1 \
  --channel-id 3 --sender-type-id 1 \
  --output .kix-seed/examples/plan.json
```

Ausgabe: Ziel, Menge, synthetische Ticket-/Artikel-Payloads und SHA-256 des vollständigen Plans.
Standardmenge 3, zugelassen 1–20. Jeder Eintrag enthält genau einen internen Klartextartikel.
Titel enthalten Run-ID und Nummer; Inhalte sind fest synthetisch. Keine Anhänge, Empfänger,
freien Nutzdaten, Rückdatierung oder Änderungen bestehender Tickets. Die Felder für Kanal und
Absendertyp müssen für einen echten Plan zuerst an der jeweiligen Instanz geprüft sein.

Plan-Dateien werden exklusiv angelegt, nicht überschrieben. Verzeichnisse müssen diesem
Benutzer gehören und privat sein (0700); Dateien privat (0600). Neue Verzeichnisse/Dateien
werden entsprechend angelegt. Symlinks werden abgewiesen. Auf macOS bei externen Pfaden
physische Pfade verwenden, beispielsweise `/private/tmp` statt des Symlinks `/tmp`.

Pläne, lokale Reviews und Journale unter `.kix-seed/` ablegen; dieses Verzeichnis ist ignoriert.
Sie enthalten keine Passwörter oder Tokens. Das ersetzt keine Prüfung anderer selbst gewählter
Dateipfade vor einem Git-Commit. Niemals echte Inhalte in Fixtures übernehmen.

## Vor einem echten Apply

Erforderlich sind ein eigener Schreibbenutzer mit minimalen benötigten Rechten, verifizierte
Zuordnungen und die nachgewiesene Begrenzung von Benachrichtigungen/Automatisierungen.
Keine automatische Nutzeranlage oder Rechteausweitung; das Lesekonto wird nicht umgewidmet.

Die Artikel-Payload setzt CustomerVisible=0, DoNotSendEmail=1 und NoAgentNotify=1. Trotzdem
löst die Ticketanlage TicketCreate aus. Diese Flags beweisen deshalb **keine** allgemeine
Unterdrückung von Mail, Jobs, Webhooks oder eigenen Automatisierungen. `.invalid`-Adressen
beweisen ebenfalls keine Isolation. Eine Netz-/SMTP-Isolation muss gesondert geprüft und
etwaige Infrastrukturänderungen gesondert beauftragt werden; der Generator ändert sie nicht.

Das lokale Safety-Review-Dokument hält konkrete Nachweise fest. Es wird technisch an Plan,
Ziel und Writer-Login gebunden. Es ist eine Aufzeichnung der Betreiberprüfung, keine vom
Programm unabhängig verifizierte Garantie. Der Operator bleibt für deren Richtigkeit und
Aktualität verantwortlich. Keine Dummy-Texte als Nachweis verwenden.

JSON-Struktur (Werte durch die tatsächlich geprüften Angaben ersetzen):

```json
{
  "plan_digest": "<SHA-256 aus der Vorschau>",
  "target_url": "https://kix-test.example.invalid/api/v1",
  "writer_login": "example-writer",
  "mail_isolation_evidence": "<konkreter geprüfter Nachweis der Versandbegrenzung>",
  "automation_evidence": "<konkreter geprüfter Nachweis zu Jobs und Automatisierungen>",
  "identity_mapping_evidence": "<konkreter geprüfter Nachweis der IDs, des internen Kanals und Absendertyps>"
}
```

Jedes Nachweisfeld umfasst mindestens 32 und höchstens 2048 Zeichen; Mindestlänge allein
beweist ausdrücklich nichts. Dokument mit 0600 schützen, keine Secrets hineinschreiben.

## Getrennte lokale Schreibkonfiguration

Erst Apply liest `.env.seed` im aktuellen Arbeitsverzeichnis oder Umgebungsvariablen mit
Prefix KIX_SEED_. Es gibt keinen Fallback auf `.env` oder die MCP-Zugangsdaten.
Beispiel für `.env.seed` (lokal ausfüllen, `chmod 600 .env.seed`):

```dotenv
KIX_SEED_BASE_URL=https://kix-test.example.invalid/api/v1
KIX_SEED_USERNAME=example-writer
KIX_SEED_PASSWORD=
KIX_SEED_TIMEOUT=15
```

URL und Login müssen exakt zum geprüften Plan passen. TLS-Verifikation, begrenzte
Antwortgrößen/Timeouts, keine Redirects/Proxy-Übernahme und eigene Session-Bereinigung
entsprechen dem bestehenden Client. Passwörter werden nie als CLI-Argumente angenommen.
Argument-/Validierungsfehler geben keine eingegebenen Werte oder Rohantworten aus.

Nach tatsächlich abgeschlossenem Review und mit dem konkret freigegebenen Plan:

```sh
uv run --frozen kix-seed apply \
  --plan .kix-seed/pilot/plan.json \
  --target-url https://kix-test.example.invalid/api/v1 \
  --approve-sha256 '<SHA-256 aus der geprüften Vorschau>' \
  --safety-review .kix-seed/pilot/review.json \
  --journal-dir .kix-seed/pilot/journal
```

Der vereinbarte erste Live-Pilot umfasst exakt drei Tickets und drei Artikel. Die technische
Obergrenze von 20 ist keine Freigabe für einen größeren Lauf. Nicht ausgefüllte Beispielwerte
oder ein beliebiger anderer Run-ID-Plan sind keine Wiederaufnahme dieses Piloten.

Exitcodes: 0 Erfolg; 2 ungültige Argumente, Bindung, private Dateien oder Konfiguration;
1 API-/I/O-Fehler oder unklarer Ausgang. Bei Ausgabefehlern/Abbruch Journal prüfen, nicht
allein aus einem Prozess-Exitcode folgern, dass nichts angelegt wurde.

## Fehler und Wiederaufnahme

Vor jedem POST wird `pending` dauerhaft gespeichert. Nach Anlage und lesender Rückprüfung
wird das Ergebnis bestätigt. Beim ersten Fehler stoppt der Lauf. Es gibt keine automatische
Wiederholung, Rücknahme, Löschung, Ergänzung oder Reparatur von Tickets/Artikeln.
Eine Ticketanlage mit anschließendem Artikelfehler kann ein Teilobjekt zurücklassen.

Beim erneuten Aufruf desselben Plans mit **demselben Journalverzeichnis** werden bestätigte
IDs lesend geprüft und übersprungen. Unklare Anlagen werden anhand des eindeutigen Markers
nur lesend gesucht: genau ein vollständig passendes Ergebnis kann übernommen werden;
kein Treffer, mehrere Treffer oder ein unvollständiges Objekt blockieren den Lauf.
Ein zuvor nicht journalisierter Marker wird niemals ungeprüft übernommen.

Journal weder löschen noch von Hand auf "bestätigt" setzen, um einen Fehler zu umgehen.
Neue Run-ID, anderer Rechner oder anderes Journal sind kein sicherer Retry. Der lokale
Dateilock verhindert parallele Prozesse desselben Journalpfades, bietet aber keine verteilte
Idempotenz. Kein stabiler Snapshot bei gleichzeitigen Änderungen durch andere Nutzer.

## Prüfstatus

Unit-/CLI-/HTTP-Tests verwenden ausschließlich synthetische Daten und lokale Mocks.
Der bestehende STDIO-Vertrag bleibt bei sieben Werkzeugen. Kein automatischer Seed-Apply
in pytest, GitHub Actions oder beim MCP-Serverstart. Jeder weitere Live-Lauf setzt die vorstehend genannten geprüften Voraussetzungen voraus.


### Ergebnis des ersten Piloten

Drei Anlagen und anschließende Wiederaufnahme ohne weitere Anlagen erfolgreich; bestehender
lesender MCP-Prozess sieht alle Pilotobjekte. KIX setzte den automatisch zugeordneten Besitzer
wegen fehlender Berechtigung zurück. Der Plan setzt keinen Owner, und die Rückprüfung garantiert
keine Besitzerzuordnung. Keine Rechteausweitung als automatische Abhilfe. Der geprüfte Bestand
ist noch kein großer oder vielfältiger Last-/Kompatibilitätstest; größere Läufe bleiben separat.
