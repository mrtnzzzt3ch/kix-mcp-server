# Was erprobt ist

„Live“ heißt: an einem echten KIX 18.38 ausprobiert. Alles andere ist durch automatische Tests mit
nachgebildeten Antworten abgedeckt.

## Plattformen

| Umgebung | Stand |
| --- | --- |
| Claude Desktop auf dem Mac | live, lesen und schreiben |
| Linux (Ubuntu 24.04), im Terminal | live, lesen und schreiben |
| Codex | live, nur lesen, mit Version 0.30.0 |
| Grafischer MCP-Client unter Linux | noch nicht geprüft |
| Windows | nicht unterstützt |
| Claude im Browser oder auf dem Handy | nicht möglich, der Server läuft nur lokal |

## KIX

KIX 18 Start und Pro sind das Ziel. Geprüft wurde eine Installation mit 18.38; ein getrennter Vergleich
beider Editionen und älterer Versionen fehlt.

## Funktionen

| Funktion | Live geprüft | Noch offen |
| --- | --- | --- |
| Tickets lesen, suchen, Verlauf | ja | – |
| Assets lesen, Felder, Kataloge | ja | – |
| Kontakte, Organisationen | ja | Ticketsuche nach Organisation mit Treffern |
| Verknüpfungen lesen | ja | – |
| FAQ-Kategorien | ja | – |
| FAQ-Artikel | nur leere Listen | Artikelinhalte |
| Anhänge auflisten | nein | alles |
| Ticket anlegen, Notiz, Status | ja | – |
| Ticketfelder ändern | Priorität | Queue, Typ, Besitzer, Verantwortlicher |
| Assets anlegen und ändern | ja | Kontakte über das Desktop-Paket |
| Verknüpfungen anlegen | ja | Ticket–Asset über das Desktop-Paket |
| Verknüpfungen entfernen | unter Linux | über das Desktop-Paket |

Die einzelnen Protokolle stehen im [Integrationsnachweis](development/integration-validation.md).
