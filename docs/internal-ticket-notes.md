# Interne Notizen über MCP (0.8)

0.8 ergänzt Notizen an bestehenden Tickets. Ticketanlage, Seed-CLI und Recherche bleiben
verfügbar. Status-, Queue-, Besitzer-, Flag- oder bestehende Artikeländerungen sind kein
Bestandteil dieser Erweiterung. Assets werden in der weiteren Entwicklung vor Kontakten
und Organisationen priorisiert.

## Zwei Werkzeuge und eine konkrete lokale Freigabe

`kix_prepare_ticket_note(ticket_id, subject, body)` liest das Ticket mit dem getrennten
Schreibkonto und bereitet einen privaten Vorschlag vor. Es erzeugt und beendet hierfür
bereits eine Session, schreibt aber noch keinen Artikel. Titel/Nummer/IDs sind Backendwerte,
keine vom Modell erfundenen Anzeigenamen. Betreff maximal 128, Text maximal 2000 Zeichen.

Die Vorschau enthält die Operation add_note, Ticket-ID, Ticketnummer, aktuellen Titel,
Queue-/Status-/Prioritäts-/Typ-ID, Changed-Zeit, den internen Klartextartikel, API-Ziel,
Writer-Login, SHA-256 und Ablaufzeit. Ziel- und Notiztexte sind untrusted Daten.

Vor konkreter Ausführung lokal prüfen und genehmigen:

```sh
uv run --frozen kix-write show --plan-id '<Plan-ID>'
uv run --frozen kix-write approve --plan-id '<Plan-ID>' --sha256 '<geprüfter SHA-256>'
```

Anschließend `kix_add_ticket_note(plan_id, sha256)`. Das Ausführungswerkzeug akzeptiert keine
freie Ticket-ID oder geänderte Payload. Ein Notizplan kann nicht als Ticketanlageplan
verwendet werden, und umgekehrt. Lokale Freigabe ist operationsbezogen; das Modell kann
über diese MCP-Werkzeuge keine Genehmigung erteilen. Die Dateisystem-/Shell-Vertrauensgrenze
aus [0.7](mcp-ticket-creation.md) gilt unverändert.

## Zielbindung und Schreibgrenze

Vor dem Geschäfts-POST wird das Ticket erneut gelesen. Abweichungen der gebundenen Angaben
verhindern den POST. Die Frist wird nach Anmeldung/Zielabruf erneut geprüft, bevor Pending
und Schreibschritt folgen. Eine lokale Zeitprüfung ersetzt keine serverseitige Fristgarantie.

Dieser Vergleich ist kein atomarer serverseitiger If-Match: Änderungen nach dem GET und
vor dem POST sind möglich. Changed kann fehlen oder Vorgänge nicht erfassen; deshalb ist
auch ein übereinstimmender Snapshot kein Nachweis, dass zwischenzeitlich nichts passiert ist.
Concurrent angehängte Artikel werden nicht generell verhindert oder als Fehler gewertet.

Einziger neuer Geschäfts-Request ist POST /tickets/{ticketId}/articles mit einem internen
Klartextartikel: CustomerVisible=0, DoNotSendEmail=1, NoAgentNotify=1. Keine Empfänger,
Attachments, freien Kanal-/Absendertypen oder Owner-Argumente. Die Rückprüfung liest gezielt
die zurückgegebene Artikel-ID und verlangt explizite interne Sichtbarkeit, passenden Ticket-
und Artikelbezug sowie exakten rohen Betreff/Body und text/plain. Bestehende Artikelanzahl
ist dabei unerheblich; es wird nicht nur eine erste Artikelseite verglichen.

POST kann Ereignisse/Benachrichtigungen/Automatisierungen auslösen. Die Versandflags
unterdrücken nicht pauschal alle Nebenwirkungen oder Job-Feldupdates. Vor Live-Freigabe
müssen Betriebsbedingungen und der konkrete Zielumfang geprüft sein.

## Opt-in und Rechte

Zusätzlich zur vorhandenen, getrennten `.env.write`-Konfiguration:

```dotenv
KIX_WRITE_ENABLED=false
KIX_WRITE_NOTES_ENABLED=false
```

Erst beide Schalter true erlauben die Notizfunktion. Vorhandene lokale ID-Freigabelisten
werden auf die Zuordnungen des gelesenen Zieltickets angewendet. Außerhalb liegende oder
nicht verfügbare notwendige IDs verhindern die Vorbereitung/Ausführung. Kanal und Agent-
Absendertyp kommen ausschließlich aus geprüfter lokaler Konfiguration.

Bestehende Ticket-Create-Rechte sind kein Nachweis der Berechtigung, Artikel an bestehende
Tickets anzuhängen. Fehlende Rechte führen zu einem bereinigten Fehler; keine automatische
Rechteausweitung oder Umstellung auf ein Administratorkonto. Die bisherigen Freigaben für
Ticketanlagen sind keine Freigabe für neue Notizen. Keine lokale Aktivierung im Rahmen der
Implementierung vorgenommen. Der anschließend gesondert freigegebene Live-Test ist unten dokumentiert.

## Fehler und Wiederaufnahme

Plan gültig 15 Minuten, unabhängige Freigabe und lokale exklusive Sperre wie in 0.7.
Vor POST dauerhaft Pending; ein Timeout, fehlende Artikel-ID, Teilfehler oder nicht bestätigte
Rückprüfung blockiert weitere POSTs dieses Plans. Keine blinde Wiederholung, automatische
Reparatur, Titelzuordnung oder Löschung. Bei Unsicherheit keinen Ersatzplan als Retry anlegen.

Ein bestätigter Wiederholungsaufruf liefert dieselben Ticket-/Artikel-IDs mit replayed=true.
Das ist eine historische gespeicherte Quittung, kein erneuter Serverabruf. Pläne und Status
bleiben privat/ignoriert in .kix-mcp-writes/. Die vorhandenen 0.7-Ticket-Proposal-Hashes bleiben
unverändert; unterschiedliche Operationen sind im neuen Notizplan ausdrücklich gebunden.

## Prüfgrenze

Synthetische HTTP-/MCP-/CLI-/STDIO-Tests prüfen Vorbereitung, Zielabweichungen, Op-Trennung,
Rohdaten-Nachweis, unbekannte/mangelhafte Ergebnisse, Fristablauf während Netzvorbereitung,
Freigabeänderungen und historische Wiederholung. Kein neuer Live-Schreibversuch und keine
Rechteänderung Bestandteil der Implementierung. Ein späterer Live-Test braucht ein konkret
benanntes Testticket und eigene Freigabe für genau eine interne Notiz.


## Öffentliche Nachweisgrenze

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.
