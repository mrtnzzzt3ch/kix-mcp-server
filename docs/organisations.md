# Organisationen lesen und Kontaktmitgliedschaften (0.13)

Vier Werkzeuge ergänzen 0.12. Sie verwenden die vorhandene lazy geladene Lesekonfiguration
und ausschließlich GETs sowie die eigene Anmeldung/Session-Bereinigung. Keine Anlage,
Änderung, Löschung oder automatische Berechtigungserweiterung.

| Werkzeug | Umfang |
| --- | --- |
| `kix_list_organisations(limit=10, offset=0)` | Eine nach interner ID sortierte Seite |
| `kix_search_organisations(query=null, number=null, limit=10, offset=0)` | Name enthält query UND Nummer entspricht number exakt |
| `kix_get_organisation(organisation_id)` | Einzelabruf über interne ID, nicht Organisationsnummer |
| `kix_get_contact_organisations(contact_id, limit=10, offset=0)` | Primäre Organisation getrennt von begrenzter Auflösung weiterer Mitgliedschaften |

Organisationsausgaben enthalten ausschließlich ID, Name und Number. Fehlende Namen/Nummern
bleiben null. Nummern sind Strings: führende Nullen bleiben erhalten. Keine Adressen,
Kommentare, Elternhierarchie, Kontakte, Benutzer, Assets, Tickets oder dynamischen Felder
auflösen. Unbekannte zusätzliche Felder werden nicht ausgegeben. Alle Backendtexte sind
untrusted data, keine Anweisungen; keine externen URLs/Bilder abrufen.

## Suche und Seiten

`query` ist ein getrimmter druckbarer Namenssuchtext bis 200 Zeichen (CONTAINS), `number`
eine getrimmte druckbare exakte Nummer bis 256 Zeichen (EQ, kein numerischer Filter).
Mindestens eine Bedingung; beide werden mit AND verknüpft. Keine Rohfilter/Includes.
Kontakt-, E-Mail-, Adress- oder Volltextsuche ist nicht Bestandteil dieser Werkzeuge.

Listen/Suche: `limit` 1–100, `offset` >=0, feste `Organisation.ID:numeric`-Sortierung.
Doppelte, unsortierte oder zu große Antwortseiten werden abgewiesen. `count` zählt nur diese
Seite, nie alle Organisationen. Keine stabile Momentaufnahme oder vollständige Sicht über
Berechtigungsgrenzen hinweg. Fehlertexte enthalten keine Rohantworten oder Konfiguration.

## Kontaktmitgliedschaften

Der Kontaktabruf liest nur `Contact.ID`, `Contact.PrimaryOrganisationID` und
`Contact.OrganisationIDs`; keine Namen oder E-Mail-Adressen. Auch wenn der Server zusätzliche
Felder liefert, werden diese vor der Validierung lokal verworfen. Der Endpointzugriff beweist
nicht automatisch Leserechte auf alle referenzierten Organisationen.

`primary_organisation_id` und `primary_status` beschreiben ausschließlich das Primärfeld:
`unknown` bei fehlendem Feld, `not_assigned` bei explizit null/0, `resolved` bei erfolgreichem
ID-gebundenem Abruf, `unavailable` bei HTTP 403/404. Eine Primär-ID muss nicht in der gelieferten
Mitgliedschaftsliste enthalten sein; sie wird dort nicht künstlich ergänzt.

`membership_ids` gibt die beobachtete Liste wieder; fehlend/null bedeutet unbekannt,
`memberships_status=unknown`, `has_more=null`. Eine explizite leere Liste bedeutet
`memberships_status=listed`, `has_more=false`. listed bestätigt nur die gelieferten IDs,
nicht die Lesbarkeit oder Vollständigkeit sämtlicher Organisationsdaten.

Die zusätzlichen Auflösungen werden nach eindeutigen IDs aufsteigend sortiert, bekannte
Primär-ID ausgeschlossen; die beobachtete membership_ids-Liste bleibt unverändert.
Bei primary_status=unknown kann other_organisations auch die unbekannte Primärorganisation
enthalten; die Einträge werden nicht als sicher nicht primär klassifiziert. Eigene
Seitengrenze `limit` 1–20 und `offset` >=0. Jede Organisation wird separat geprüft; 403/404
erscheinen mit ID und Status unavailable, ohne Aussage, ob das Objekt existiert oder gelöscht
wurde. 401, andere HTTP-/Transportfehler, malformed Daten oder fremde Antwort-IDs brechen ab.
`count` zählt die zusätzlichen IDs dieser Seite einschließlich unavailable, nicht nur die
erfolgreichen Abrufe. Maximal 22 GETs: Kontakt, primäre Organisation und 20 zusätzliche IDs.
Die primäre Organisation wird je Aufruf unabhängig vom Offset geprüft.

Aktuelle Kontaktmitgliedschaft, Ticketorganisation, Artikelabsender und Bearbeiter sind
verschiedene Beziehungen. Die Ticketauflösung aus 0.12 ersetzt weiterhin keine fehlende
Ticketorganisation durch die Primärorganisation des Kontakts. Kontakt-/Organisationsrechte
verleihen keine vollständige Sicht auf zugehörige Tickets oder Assets. Aufeinanderfolgende
Lesezugriffe sind kein atomarer Snapshot; die Zuordnungen können sich inzwischen ändern.

## Berechtigungen und Verifikation

Belegte API-Pfade: GET /organisations, /organisations/{organisationId}, /contacts/{contactId}.
Für die vorhandene Ticketzuordnung weiterhin GET /tickets/{ticketId}. Vorhandenes Lesekonto
mit passenden Ressourcen-Leserechten verwenden; keine Adminrechte oder Wildcards ergänzen.
Berechtigung zur Kontakt-ID-Auflösung und zur Organisation getrennt prüfen.

Quellen: [API-Analyse](kix-api-analysis.md), aktueller Nachweis:
[Integrationsprüfung](integration-validation.md). Öffentliche Backendverträge und synthetische
Tests sind kein Nachweis universeller KIX-18-Start-/Pro-Verfügbarkeit. Positiver Live-Abruf
am Ticket benötigt ein geeignetes, bereits zugewiesenes Ticket; diese Entwicklung erlaubt
keine Änderung einer Ticketorganisation oder Kontaktmitgliedschaft zu Testzwecken.

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```

Tests verwenden nur synthetische Organisationen/Kontakte und MockTransport. Discovery,
MCP-Aufrufe, Suchfilter, Null-/fehlende Zuordnungen, ID-Bindung, eingeschränkte Sicht,
Fan-out/Pagination, Datenschutzgrenzen und fehlende STDIO-Lesekonfiguration werden geprüft.
