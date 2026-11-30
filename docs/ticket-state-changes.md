# Gezielte Ticket-Statusänderungen (0.9)

0.9 erweitert die vorhandene lokale Vorschau-/Freigabekette um genau eine Operation:
Ändern von Ticket.StateID. Bestehende Recherche-, Anlage- und Notizwerkzeuge bleiben erhalten.
Die Implementierungsfreigabe allein erlaubt keinen Live-Statuswechsel. Konkrete frühere Betreiberprüfungen
werden nicht öffentlich mitgeliefert.

## Vorbereitung und Ausführung

`kix_prepare_ticket_state(ticket_id, state_id)` lädt das Ticket und die Definition des
gewünschten Status samt Statustyp. Positive IDs, lokale Freigabelisten und ein gültiger
Zielstatus sind erforderlich. Erlaubte Typnamen: new, open und die vom Backend für Schließen
verwendete Präfixfamilie close. Wartestatus (pending) und andere Typen bleiben ausgeschlossen.
IDs oder Namen werden nicht aus einer Standardinstallation geraten. Ein bereits gesetzter
Zielstatus erzeugt keinen Vorschlag und keinen Schreibrequest.

Die Vorschau bindet Ticket-ID/-nummer, Titel, Queue, bisherigen Status und verfügbaren
Statusnamen, Priorität, Tickettyp, Besitzer, Verantwortlichen, Sperr-ID/-name und Changed.
Für die Statusoperation sind Changed, Besitzer-/Verantwortlichen-ID und Sperrdaten notwendig;
unvollständige Daten blockieren die Vorbereitung. Der neue Status wird mit ID, Name, Typ-ID,
Typname und Gültigkeit gebunden. Namen sind unvertrauenswürdige Backenddaten, keine Anweisungen.

`may_unlock=true` kennzeichnet die backendseitige Entsperrung bei einem schließenden Status.
Das ist Teil der zu prüfenden Vorschau. Die Freigabe gilt für diesen möglichen Nebeneffekt mit.
Es werden weder LockID noch OwnerID oder andere Felder in den PATCH aufgenommen.

Lokal den gespeicherten Plan prüfen und unabhängig genehmigen:

```sh
uv run --frozen kix-write show --plan-id '<Plan-ID>'
uv run --frozen kix-write approve --plan-id '<Plan-ID>' --sha256 '<SHA-256>'
```

`kix_set_ticket_state(plan_id, sha256)` akzeptiert danach ausschließlich diesen Plan.
Vor dem Schreiben werden das Ticket und die Statusdefinition erneut gelesen und verglichen;
die 15-Minuten-Frist wird nach diesen Netzwerkaufrufen nochmals geprüft. Dann werden Pending
und eine lokale Zielsperre dauerhaft gespeichert. Einziger Geschäftsrequest:

```json
{"Ticket":{"StateID":4}}
```

Die 4 ist eine Beispiel-ID, keine Empfehlung für eine reale Installation.

PATCH /tickets/{ticketId} muss eine passende TicketID zurückgeben (das offizielle Backend
liefert diese als Zeichenfolge). Der anschließende GET muss den Zielstatus bestätigen;
Nummer, Titel, Queue, Priorität, Typ, Besitzer und Verantwortlicher müssen den gebundenen
Werten entsprechen. Beim Schließen muss der gelieferte Sperrname unlock sein, sonst müssen
Sperr-ID und -name unverändert sein. Abweichungen werden als unbestätigter Ausgang behandelt,
nicht automatisch repariert. Die Quittung enthält den rückgelesenen Sperrzustand.

## Separate Aktivierung

Zusätzlich zur bestehenden `.env.write`-Konfiguration:

```dotenv
KIX_WRITE_ENABLED=false
KIX_WRITE_STATE_CHANGE_ENABLED=false
KIX_WRITE_ALLOWED_TARGET_STATE_IDS=[]
```

Beide Schalter müssen ausdrücklich aktiviert werden und die Liste muss die konkret
geprüften Zielstatus enthalten. Die vorhandenen Queue-/Status-/Prioritäts-/Typ-Freigabelisten
begrenzen weiterhin das Ausgangsticket; Zielstatus stehen in einer separaten Liste.
Keine dauerhafte Aktivierung, Rechteerweiterung oder Konfigurationsänderung durch die
Implementierung. Statusvorbereitung benötigt lesende Status-/Statustyp-Rechte, Ausführung
die tatsächlich auf der Installation erforderlichen Update-Rechte. Kein Admin-Fallback.

## Unklare Ergebnisse, Konkurrenz und Nebenwirkungen

Neben dem Plan-Lock schützt ein lokaler Ticket-Lock dieselbe normalisierte API-URL und
Ticket-ID über mehrere Statuspläne und Schreibkonten in derselben lokalen Ablage hinweg.
Ein dauerhafter Pending-Marker blockiert weitere Statusvorbereitungen und Statusausführungen
für dieses Ziel, bis der Betreiber den Ausgang manuell geklärt hat. Der Marker wird erst
nach erfolgreicher Rückprüfung und Speicherung der bestätigten Quittung entfernt. Ein
Abbruch zwischen Bestätigung und Entfernen kann konservativ weiter blockieren. Kein
automatisches Zurücksetzen, Umgehen durch einen Ersatzplan oder automatischer Retry.

Diese Zielsperre gilt nur für Statusoperationen in derselben lokalen Ablage. Sie koordiniert
keine fremden API-Clients, Ticketnotizen, andere Rechner oder getrennte Arbeitsverzeichnisse.
Es gibt keinen atomaren serverseitigen If-Match: Änderungen zwischen letztem GET und PATCH
bleiben möglich. Changed hat keine verteilte Sperrwirkung; die Rückprüfung bestätigt nur
beobachtete Felder, keine globale Nebenwirkungsfreiheit oder einen stabilen Snapshot.

KIX kann beim Schließen bereits vor einem späteren Fehler entsperrt haben. Auch ein
fehlgeschlagener PATCH darf deshalb nicht als garantiert unverändert gewertet werden.
Statusereignisse können Jobs, Benachrichtigungen oder weitere Änderungen auslösen; diese
Operation hat keine artikelbezogenen Versand-Unterdrückungsflags. Keine E-Mailfreiheit aus
der Tatsache ableiten, dass nur StateID gesendet wird.

Ein bestätigter Wiederholungsaufruf liefert dieselbe gespeicherte Quittung mit replayed=true,
mit Rückbindung an Plan-/Ticket-/bisherige-/neue Status-ID. Er führt keinen weiteren KIX-Aufruf
aus und bestätigt nicht den heutigen Zustand. Die vorhandenen Ticket-/Notizplan-Hashes
bleiben unverändert; jeder Operationstyp kann nur durch sein passendes Tool ausgeführt werden.

## Prüfung

Tests verwenden ausschließlich synthetische HTTPX-Mocks. Geprüft sind Discovery und Aufruf
beider Tools, unabhängiges CLI-show/approve, echter STDIO-Start mit deaktivierten Schreibtools,
Status-/Ticketabweichungen, unvollständige IDs, lokale Opt-ins und Freigaben, TTL nach
Netzvorbereitung, Timeout/403/500, fehlerhafte Rückprüfung, persistente Zielsperre über mehrere
Pläne und konkurrierende Ausführungen sowie historische Quittungen. Live-Aufrufe sind
kein Bestandteil dieser automatisierten Tests.


## Öffentliche Nachweisgrenze

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.
