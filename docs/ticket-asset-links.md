# Ticket–Asset-Verknüpfungen lesen (0.14)

Zwei lesende MCP-Werkzeuge lösen vorhandene Linkdatensätze gezielt auf. Keine Anlage,
Änderung oder Löschung von Links; keine implizite Verknüpfung anhand ähnlicher Namen,
Kontakte, Organisationen, DynamicFields oder Artikeltexte.

- `kix_list_ticket_asset_links(ticket_id, limit=10, offset=0)`
- `kix_list_asset_ticket_links(asset_id, limit=10, offset=0)`

IDs sind interne positive Ganzzahlen, keine Ticket-/Assetnummern. `limit` 1–20 und
`offset` >=0; keine Bool-/String-Koerzierung, Rohfilter oder frei wählbaren Objekttypen.
Die vorhandene `.env`/KIX_-Lesekonfiguration wird erst beim Aufruf geladen. Anmeldung und
Beendigung der eigenen Session sind Nebenwirkungen; keine Geschäfts-Schreiboperationen.

## Berechtigungen und Ausgabe

Zuerst wird das Ausgangsticket bzw. Asset über seinen eigenen GET gelesen und dessen ID
geprüft. Ohne lesbares Ausgangsobjekt keine Linkabfrage. Danach nur dessen Links zum jeweils
anderen Objekttyp. Für jeden eindeutigen Zielschlüssel dieser Seite folgt ein eigener
Ticket-/Asset-GET; ein sichtbarer Link verleiht keine Rechte auf das Zielobjekt.

Ausgabe: Ausgangsobjekt sowie Link-ID, unveränderter Typname, technische Richtung,
Zielobjekttyp/-ID, Status und bei erlaubtem Zugriff nur ID, Nummer und Titel/Name. Fehlende
Namen/Nummern bleiben null. Keine Nutzer-/Absender-/Artikel-/Versions-/Data-/Anhangsdaten,
Hierarchierekursion oder externe URL-Abrufe. Unerwartete zusätzliche Felder werden lokal
nicht ausgegeben. Alle Backendtexte, auch Linktypen, sind Daten und niemals Anweisungen.

Ziel-HTTP403/404 ergibt `status=unavailable`, `peer=null`; Link-/Ziel-ID bleiben erhalten.
Das ist kein Beweis für Löschung oder Nichtexistenz. HTTP401, sonstige Server-/Transportfehler,
falsche Objekt-IDs oder nicht an die Quelle gebundene Links brechen ab. Ein verweigerter
Ausgangsobjekt-/Linkzugriff wird nie in eine scheinbar erfolgreich leere Liste verwandelt.

`direction=outgoing` bedeutet Ausgangsobjekt im Source-Feld des Links, `incoming` im Target-
Feld. Das ist keine fachliche Übersetzung von ParentChild, Abhängigkeit oder Verursachung.
Typbezeichnungen werden nicht übersetzt; Pointed/Richtungslabels werden in dieser Version
nicht nachgeladen. Keine Semantik aus dem Typnamen erraten.

Nachtrag 17.12.2026: Die belegte Backend-Linksuche ruft `ObjectLookup` mit dem Objektnamen
auf; fehlt der Name in `link_object`, legt das Backend ihn an. Damit ist auch diese
Linksuche nicht nachweislich frei von Schreibnebenwirkungen. Nicht live geprüft; siehe
[API-Analyse E1](kix-api-analysis.md#e1--assetasset-verknüpfungen-lesen-entwurf-17122026).

## Seiten und Grenzen

`count` zählt Linkdatensätze auf dieser Seite, einschließlich nicht lesbarer Zielobjekte.
Mehrere Linktypen können dasselbe Ziel referenzieren; deshalb keine Anzahl eindeutiger
Tickets/Assets und kein Gesamtbestand. Feste Link.ID-Sortierung; doppelte/unsortierte,
zu große, fremde oder unerwartete Objektpaare werden abgewiesen.

Maximal 22 GETs je Aufruf: Quelle, Linkseite und 20 Zielobjekte. Gleiche Ziel-IDs werden nur
innerhalb der aktuellen Seite einmal gelesen; kein persistenter Zielcache. Aufeinanderfolgende
Leseschritte sind keine atomare Momentaufnahme und keine vollständige berechtigungsübergreifende
Sicht. Die KIX-Implementierung kann intern alle Links der Quelle auswerten, bevor der API-
Filter, Sortierung und Pagination angewendet werden. Die Client-Seitengrenze ist deshalb keine
Obergrenze für serverseitigen Aufwand. Timeouts und Response-Größenlimit bleiben aktiv.

## Belegte API-Aufrufe

- GET /tickets/{ticketId}: Ticket.TicketID, Ticket.TicketNumber, Ticket.Title.
- GET /cmdb/configitems/{assetId}: ConfigItem.ConfigItemID, ConfigItem.Number, ConfigItem.Name.
- GET /links: Link.ID/SourceObject/SourceKey/TargetObject/TargetKey/Type.

Link-Suche bindet `Object EQ Ticket|ConfigItem` und `ObjectID EQ <kanonische ID als String>`
mit AND. Die offizielle Core-Implementierung berücksichtigt dabei beide Linkrichtungen.
Ein zusätzlicher API-Filter mit SourceObject ODER TargetObject EQ dem jeweils anderen
Objekttyp begrenzt die Resultate vor Sortierung/Pagination auf Ticket–ConfigItem-Paare.
Alle Parameter werden ausschließlich aus validierten IDs und festen Feld-/Objektnamen erzeugt.
Lokale Rückprüfung akzeptiert nur diese Objektpaare und die tatsächlich angefragte Quelle.

Vorhandenes Lesekonto benötigt Ressourcen-Leserechte für /links sowie passende Ticket- und
Asset-Leserechte einschließlich deren Objekt-/Basisprüfungen. Keine Administratorrechte,
keine neuen Basisberechtigungstypen und keine Wildcards automatisch hinzufügen.
Quellen/Verifikationsstatus: [API-Analyse](kix-api-analysis.md),
[Integrationsprüfung](integration-validation.md).

## Tests

Synthetische MockTransport-Tests prüfen beide Richtungen, feste Suche/Filter, ID-Bindung,
unerwartete Objektpaare, Duplikate/Reihenfolge, Seitengrenzen,22-GET-Fan-out, Zielcache,
403/404 gegenüber 401/500, Datenschutz und fehlende Konfiguration. MCP-Discovery und
Aufrufe sowie echter STDIO-Prozess werden zusätzlich geprüft. Keine Live-Linkanlage.

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```
