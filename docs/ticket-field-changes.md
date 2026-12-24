# Ticketfelder ändern (opt-in, unveröffentlicht)

Queue, Priorität, Typ, Besitzer und Verantwortlichen eines **offenen** Tickets ändern, nach
demselben Muster wie die [Statusänderung](ticket-state-changes.md): Vorschau, unabhängige
lokale Freigabe, genau ein PATCH, Rückprüfung.

**Stand:** implementiert und synthetisch getestet. **Live geprüft ist nur der Prioritätswechsel**
(24.12.2026, Testsystem, Claude Desktop). Queue, Typ, Besitzer und Verantwortlicher sind
nicht live belegt; siehe [Live-Test](#live-test-auf-dem-testsystem). Gebaut wurde vor der
Vorabprüfung am Testsystem (Ausnahme von „erst Testsystem, dann bauen“, am 24.12.2026 mit dem
Betreiber gewählt). Die Entwicklung ist keine Live-Freigabe.

## Werkzeuge

Modul `ticket_fields`, nicht im nativen Standard; im [Desktop-Paket](#im-desktop-paket)
enthalten, dort aber abgeschaltet, bis der Schalter gesetzt ist:

```sh
KIX_MCP_MODULES='["tickets","ticket_fields"]'
```

- `kix_prepare_ticket_fields(ticket_id, queue_id?, priority_id?, type_id?, owner_id?,
  responsible_id?)` liest das Ticket, seinen Status und jedes Ziel einzeln und speichert
  einen Vorschlag. Mindestens ein Ziel; **mehrere Felder teilen sich einen Plan**
  (Betreiberentscheidung 23.12.2026). Werte, die das Ticket schon hat, werden weggelassen.
- `kix_set_ticket_fields(plan_id, sha256)` führt genau den freigegebenen Plan aus.

Die IDs für Queue, Priorität und Typ liefert `kix_list_ticket_catalogs`. Benutzer-IDs nennt
der Betreiber; es gibt keine Benutzersuche.

## Was abgelehnt wird

- Tickets, deren Status nicht vom Typ `new` oder `open` ist: geschlossene (Betreiber-
  entscheidung 23.12.2026), wartende, zusammengeführte und entfernte.
- Ziele außerhalb der lokalen Freigabelisten, ungültige Ziele (nur ValidID 1) und Benutzer,
  die kein gültiger Agent sind.
- **Benutzer 1** als Besitzer oder Verantwortlicher: Das Backend erzwingt für diesen Besitzer
  ein Entsperren. Steht die 1 in einer Freigabeliste, wird die Anfrage trotzdem abgelehnt.
- Ziele, die das Schreibkonto nicht lesen darf. Die Meldung nennt dann die fehlende Leseroute,
  z. B. `GET /system/ticket/queues/{id}`.

## Konfiguration

Zusätzlich zur vorhandenen `.env.write` (allgemeiner Schalter, Schreibkonto, Kanal-/
Absendertyp und die vier Listen für das Ausgangsticket):

```dotenv
KIX_WRITE_TICKET_FIELDS_ENABLED=false
KIX_WRITE_ALLOWED_TARGET_QUEUE_IDS=[]
KIX_WRITE_ALLOWED_TARGET_PRIORITY_IDS=[]
KIX_WRITE_ALLOWED_TARGET_TYPE_IDS=[]
KIX_WRITE_ALLOWED_TARGET_OWNER_IDS=[]
KIX_WRITE_ALLOWED_TARGET_RESPONSIBLE_IDS=[]
```

Eine leere Liste sperrt das Feld. Die Listen `KIX_WRITE_ALLOWED_QUEUE_IDS`, `…_STATE_IDS`,
`…_PRIORITY_IDS` und `…_TYPE_IDS` begrenzen weiterhin, **welche Tickets** angefasst werden
dürfen; die Ziel-Listen begrenzen, **wohin** geändert wird. Eine Ziel-Queue muss nicht in der
ersten Liste stehen. Dann liegt das Ticket nach dem Wechsel außerhalb des lokal erlaubten
Bereichs und kann von hier nicht mehr geändert werden.

Benötigte KIX-Rechte des Schreibkontos: Ticket lesen und ändern (wie bei der Statusänderung)
sowie READ auf `/system/ticket/states` einschließlich `/system/ticket/states/types`, auf die Einzelrouten der betroffenen Felder
(`/system/ticket/queues`, `/priorities`, `/types`) und bei Besitzer/Verantwortlichem auf
`/system/users`. Rechte werden nicht automatisch vergeben.

## Im Desktop-Paket

Unveröffentlicht (nach 0.40.0). Das gemeinsame Paket bringt beide Werkzeuge mit; `.env.write`
und `KIX_MCP_MODULES` entfallen dort. Im Dialog **Änderungen aktivieren**, das Schreibkonto
eintragen und:

- **Ticketfelder ändern erlauben** einschalten;
- mindestens eine der fünf Listen **Erlaubte Ziel-Queues / -Prioritäten / -Tickettypen /
  -Besitzer / -Verantwortliche** füllen (IDs mit Komma). Eine leere Liste sperrt das Feld;
- wie bei den anderen Ticketfunktionen die beiden Artikel-IDs und die vier Listen für das
  Ausgangsticket ausfüllen.

Fehlt jede Ziel-Liste oder ist eine ungültig, bleibt nur diese Funktion gesperrt; Recherche,
Notizen und Statuswechsel laufen weiter. Freigegeben wird im lokalen Helfer **KIX Freigabe**
wie bei jedem anderen Vorschlag. Die Kurzliste nennt nur Operation und Ticket-ID; Namen,
Logins und Zielwerte stehen erst in der vollständigen Anzeige vor der Entscheidung. Ein
Betreiberprofil (Expertenweg) trägt dieselben Listen unter `ticket.allowed_target_*_ids`.
Mit dem echten Claude Desktop und KIX ist dieser Weg noch nicht geprüft.

## Freigabe und Ausführung

Nativ ohne Paket:

```sh
uv run --frozen kix-write show --plan-id '<Plan-ID>'
uv run --frozen kix-write approve --plan-id '<Plan-ID>' --sha256 '<SHA-256>'
```

Die Vorschau bindet das Ticket (IDs, Nummer, Titel, Status, Sperre, Changed und die
gelesenen Anzeigenamen), den aktuellen Status samt Typ und jedes Ziel mit ID, Name bzw.
Login und Gültigkeit. `may_notify` ist wahr, sobald Queue, Besitzer oder Verantwortlicher
geändert werden.

Vor dem PATCH werden Ticket, Status und alle Ziele erneut gelesen und verglichen; jede
Abweichung bricht ohne Schreiben ab. Der einzige Geschäftsrequest enthält nur die geplanten
Felder, zum Beispiel:

```json
{"Ticket":{"QueueID":7,"PriorityID":4,"OwnerID":8}}
```

Die Zahlen sind Beispiele. Danach wird das Ticket zurückgelesen: Die geänderten Felder müssen
die Zielwerte tragen, die übrigen der fünf Felder sowie Nummer, Titel, Status und Sperre
unverändert sein. Setzt eine Automation der Installation dabei selbst ein weiteres Feld
(etwa den Verantwortlichen beim Besitzerwechsel), gilt der Ausgang als unklar.

## Unklare Ergebnisse und Nebenwirkungen

- **Teiländerungen sind möglich.** Das Backend setzt die Felder nacheinander (Queue, Typ,
  Priorität, Besitzer, Verantwortlicher). Bricht es mittendrin ab, bleibt ein Teil gesetzt.
  Jede Abweichung in der Rückprüfung gilt deshalb als unklarer Ausgang: Der Plan bleibt
  `pending`, nichts wird wiederholt oder repariert.
- Die lokale Zielsperre ist dieselbe wie bei Statusänderungen. Ein unklarer Ausgang sperrt
  weitere Feld- **und** Statusänderungen an diesem Ticket, bis der Betreiber den Zustand in
  KIX geklärt hat. Kein automatisches Entfernen des Markers, kein Ersatzplan. Wie bei der
  Statusänderung gibt es dafür noch kein Abschlusswerkzeug; der Marker bleibt bis zur
  manuellen Klärung durch den Betreiber in der lokalen Ablage stehen.
- **Benachrichtigungen:** Queue-, Besitzer- und Verantwortlichenwechsel können laut
  Backend-Quelltext Agenten benachrichtigen. Über die API lässt sich das nicht unterdrücken.
  Prioritäts- und Typwechsel lösen Ereignisse aus, auf die Jobs der Installation reagieren
  können. Keine Nebenwirkungsfreiheit behaupten.
- Kein atomarer Vergleich auf dem Server: Zwischen letztem Lesen und PATCH sind fremde
  Änderungen möglich. Die Sperre gilt nur lokal.
- Eine bestätigte Wiederholung liefert die gespeicherte Quittung ohne Netzwerk.

## Grenzen

- Keine Status-, Titel-, Kontakt-, Sperr- oder dynamischen Felder; kein freier Ticket-Patch.
- Keine Namensauflösung für Benutzer, keine Benutzersuche.
- Die Ziel-Queue sollte für das Schreibkonto lesbar sein. Sonst scheitert das Zurücklesen
  nach dem Wechsel, und der Ausgang gilt als unklar, obwohl KIX die Änderung ausgeführt hat.
- Die interaktive Profilanlage des alten Helfers fragt nicht nach Ticketfeldern; dort bleibt
  der Weg über die Profildatei.

## Live-Test auf dem Testsystem

**24.12.2026, Prioritätswechsel:** Testpaket 0.40.2 in Claude Desktop (macOS), Richtlinie
aus einem Betreiberprofil, Freigabe im Helfer **KIX Freigabe**. Ein offenes Testticket
wurde von einer Priorität auf eine andere gestellt; Vorschau, Freigabe, PATCH und
Rückprüfung liefen ohne Fehler, die Quittung meldet `changed_and_bound_fields`, die Sperre
blieb unverändert (`unlock`). Damit sind für diesen Fall belegt: der Einzelabruf der
Priorität und des Status im Schreibkonto, der PATCH mit `PriorityID` und das Zurücklesen.

**Offen:**

- Queue, Typ, Besitzer und Verantwortlicher (Einzelabrufe, Leserechte des Schreibkontos,
  Antwortformen). Scheitert ein Abruf an Rechten, nennt die Meldung die Route; weicht eine
  Antwortform ab, lautet sie „invalid … ticket field metadata“. In beiden Fällen wird nichts
  geschrieben.
- Ob die Sperre nach einem Besitzerwechsel unverändert bleibt (sonst meldet die Rückprüfung
  „uncertain“) und welche Benachrichtigungen KIX bei Queue-, Besitzer- und
  Verantwortlichenwechsel tatsächlich verschickt.
- Mehrere Felder in einem Plan gegen das echte Backend.

Entwurf und Belege: [Entwurf](superpowers/specs/2026-12-20-ticket-field-writes-design.md),
[API-Analyse](kix-api-analysis.md#ticketfelder-ändern-kix_prepare_ticket_fields--kix_set_ticket_fields).
