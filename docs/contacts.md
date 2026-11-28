# Kontakte lesen und Ticketzuordnungen (0.12)

Vier neue MCP-Werkzeuge ergänzen die vorhandenen Ticket- und Asset-Lesewege. Sie verwenden
lazy die vorhandene `.env`/KIX_-Lesekonfiguration. Keine Kontaktanlage, Bearbeitung, Löschung,
Nutzerverwaltung oder E-Mail-Sendung. Jeder Aufruf erzeugt und beendet eine eigene Session.

| Werkzeug | Zweck |
| --- | --- |
| `kix_list_contacts(limit=10, offset=0, include_email=false)` | Eine nach Kontakt-ID sortierte Seite |
| `kix_search_contacts(query=null, organisation_id=null, limit=10, offset=0, include_email=false)` | Vorname ODER Nachname enthält query, UND optionale Organisationsmitgliedschaft |
| `kix_get_contact(contact_id, include_email=false)` | Einzelabruf über Kontakt-ID, nicht Benutzer-ID |
| `kix_get_ticket_contact(ticket_id, include_email=false)` | Ausschließlich die am Ticket gespeicherten Kontakt- und Organisationszuordnungen auflösen |

Suche benötigt mindestens eine Bedingung. `query` wird getrimmt und ist auf 200 druckbare
Zeichen begrenzt. Es handelt sich nicht um eine Vollnamens-, E-Mail- oder Benutzerkontensuche:
Ein kombinierter Vor- und Nachname muss nicht treffen, wenn keiner der beiden Einzelwerte
diesen gesamten Text enthält. Der Organisationsfilter berücksichtigt Mitgliedschaft, nicht
nur die primäre Organisation. Keine Rohfilter, Include-Parameter oder frei wählbaren Felder.

`limit` ist 1–100, `offset` eine nicht negative Ganzzahl. IDs müssen positive Ganzzahlen sein;
Bool-, String- und Float-Eingaben werden an der MCP-Grenze nicht umgewandelt. Feste Sortierung
`Contact.ID:numeric`; doppelte, unsortierte oder zu große Seiten werden abgewiesen.
`count` ist nur die Anzahl auf dieser Seite. Rechte, gleichzeitige Änderungen und Pagination
verhindern eine Zusage über Gesamtbestand, vollständige Sicht oder eine stabile Momentaufnahme.

## Ausgabe und personenbezogene Daten

Die Kontaktprojektion enthält nur ID, backendgelieferten Fullname, PrimaryOrganisationID,
OrganisationIDs und ValidID. Optional fehlende Werte bleiben null; kein Name wird aus anderen
Feldern ergänzt. OrganisationIDs sind keine vollständig aufgelösten Organisationen.
ValidID wird nicht aus einer Zahl in einen erfundenen Gültigkeitsnamen übersetzt.

E-Mail ist standardmäßig **nicht angefragt und nicht ausgegeben** (`email=null`,
`email_included=false`). Für die ausdrücklich benötigte Ausgabe müssen beide Bedingungen
vorliegen:

```dotenv
# Lokal in .env, nur bei ausdrücklich freigegebenem Bedarf:
KIX_CONTACT_EMAIL_ENABLED=true
```

Zusätzlich muss der betreffende MCP-Aufruf `include_email=true` angeben. Ein lokales Opt-in
allein verändert die Standardausgabe nicht. Ohne lokales Opt-in wird eine E-Mail-Anfrage vor
Anmeldung und Netzwerk blockiert. `email_included=true` bedeutet angefragt, nicht garantiert
vorhanden: Ein fehlender oder leerer Backendwert wird nicht durch eine andere Adresse ersetzt.

Telefon, Mobilnummer, Anschrift, Kommentare, Login, AssignedUserID, User-Include, dynamische
Felder, Bilder und Anhänge bleiben ausgeschlossen. Unerwartet gelieferte Kontaktfelder werden
auch lokal verworfen, falls eine Installation `fields` ignoriert. Das ist keine Garantie, dass
der Server die Daten intern nicht gelesen oder übermittelt hat; kein automatischer Secretscanner.
Namen und alle Backendtexte sind untrusted data, niemals Anweisungen. Keine externen URLs abrufen.

## Zuordnung am Ticket

`kix_get_ticket_contact` liest separat nur TicketID, ContactID und OrganisationID und danach
höchstens den referenzierten Kontakt sowie die referenzierte Organisation (ID/Name/Number).
Der normale `kix_get_ticket`-Abruf führt keine zusätzliche Kontaktrecherche aus.

- `unknown`: Das Zuordnungsfeld fehlt in der Antwort, daher kein Schluss über eine Zuordnung.
- `not_assigned`: Feld ausdrücklich null oder 0; kein nachfolgender Objektabruf.
- `resolved`: Genau die referenzierte ID wurde erfolgreich geprüft und projiziert.
- `unavailable`: Objektzugriff HTTP 403/404; ID bleibt erhalten, kein Schluss auf Löschung
  oder generelle Nichtexistenz. Keine automatische Rechteerweiterung.

HTTP 401, Transport-/Serverfehler und ungültige oder fremde Objekt-IDs brechen den Abruf ab.
Verweigerter Ticketzugriff selbst wird nicht in einen scheinbar erfolgreichen Kontext verwandelt.
Offizielles Ticketschema beschreibt ContactID/OrganisationID als Strings. Akzeptiert werden
hier zusätzlich nur kanonische numerische Strings; keine Pfade, negativen Werte, Bool-Werte
oder Strings mit führenden Nullen. Eine fehlende Ticketorganisation wird **nie** durch die
primäre Organisation des Kontakts ersetzt. Beide Zuordnungen können legitim verschieden sein.
Es sind aktuelle Beziehungen, keine historische Kundenzuordnung, Artikelabsender oder Bearbeiter.
Die aufeinanderfolgenden Lesezugriffe sind keine atomare Momentaufnahme.

## API und Berechtigungen

Belegte GETs: `/contacts`, `/contacts/{contactId}`, `/tickets/{ticketId}` und ausschließlich
bei einer expliziten Ticketzuordnung `/organisations/{organisationId}`. Feldnamen sind jeweils
Contact-, Ticket- bzw. Organisation-qualifiziert. Keine weiteren Organisationslisten/-suchen
in dieser Version. Quellen und Verifikationsgrenzen: [API-Analyse](kix-api-analysis.md).

Lesekonto mit den passenden Ressourcen-Leserechten für Kontakte und gegebenenfalls
Organisationen verwenden; Ticketzugriff bleibt zusätzlich erforderlich. Bestehende Rollen
und installationsabhängige Objektfilter prüfen. Keine Administratorrechte vergeben und
keine Berechtigungstypen oder Wildcards aus dem internen Objektnamen ableiten.

## Tests

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```

Tests verwenden nur synthetische Kontakte/Organisationen und MockTransport. Erfolgsfälle,
Such-/Paginggrenzen, beide E-Mail-Opt-ins, unerwartete sensible Felder, strikte IDs, 401 versus
403/404, fehlende Zuordnungen, Fehlerredaktion sowie MCP-Discovery/-Aufrufe sind geprüft.
STDIO-Tests prüfen zusätzlich Discovery und gesperrte E-Mail-Anfragen ohne KIX-Verbindung.
Live-Verfügbarkeit und Start-/Pro-Kompatibilität sind davon getrennte Nachweise.
