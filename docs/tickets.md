# Tickets lesen und suchen

Frag in normaler Sprache. Claude wählt das passende Werkzeug:

| Werkzeug | Liefert |
| --- | --- |
| `kix_search_tickets` | Treffer nach den Bedingungen unten |
| `kix_list_tickets` | eine Seite aller sichtbaren Tickets, älteste zuerst |
| `kix_get_ticket` | ein Ticket mit Besitzer, Verantwortlichem, Typ, Sperre und Zeiten |
| `kix_list_ticket_articles` | Nachrichten und Notizen als Klartext |
| `kix_list_ticket_history` | protokollierte Änderungen |
| `kix_get_ticket_timeline` | Artikel und Änderungen gemeinsam, zeitlich sortiert |
| `kix_list_ticket_catalogs` | Queues, Status, Prioritäten und Typen mit ihren IDs |

## Wonach du suchen kannst

| Bedingung | Hinweis |
| --- | --- |
| Text | in Titel oder Ticketnummer; **nicht** in den Nachrichten |
| exakte Ticketnummer | führende Nullen bleiben erhalten |
| Queue, Status | exakter Name aus KIX oder ID |
| Besitzer, Verantwortlicher | aktueller Login oder Benutzer-ID; keine Klarnamen |
| Kontakt, Organisation | ID der direkten Zuordnung am Ticket |
| erstellt ab / vor | |
| zuletzt geändert ab / vor | letzte Änderung, nicht irgendein Ereignis im Verlauf |

Mehrere Bedingungen gelten gemeinsam. Beispiel:

```text
Suche Tickets in der Queue „Service Desk“, die seit dem 1. November 2026 angelegt wurden und noch den
Status „open“ haben.
```

**Zeiten** sind KIX-Serverzeit. Claude übergibt sie als `JJJJ-MM-TT HH:MM:SS`; „ab“ schließt den
Zeitpunkt ein, „vor“ schließt ihn aus. Es wird nichts umgerechnet.

**„Offen“ ist mehrdeutig:** Der Status `open` umfasst nicht auch `new` oder wartende Tickets. Frag diese
Status einzeln ab.

**Tickets eines Kunden:** Gesucht wird, was am Ticket eingetragen ist. Dass ein Kontakt zu einer
Organisation gehört, macht sie nicht zur Organisation des Tickets.

## Was zu beachten ist

- **Seiten:** höchstens 100 Tickets oder Änderungen, höchstens 20 Artikel auf einmal. `count` ist die
  Anzahl auf dieser Seite, nicht die Gesamtzahl.
- **Kürzung:** Artikel standardmäßig auf 4.000 Zeichen, höchstens 20.000; je Seite 50.000 zusammen.
  Gekürzte Texte sind mit `body_truncated` markiert.
- **Zeitleiste:** Bei `has_more` gibt es weitere Einträge. Vollständig ist sie erst bei
  `pagination_complete`; ungekürzt erst bei `content_complete`.
- **Interne Notizen** sind enthalten, wenn das Lesekonto sie sehen darf.
- **Namen fehlen?** Dann bleibt das Feld leer. Der Server rät keine Namen aus IDs.
- Links und Bilder in Nachrichten werden nie abgerufen. Nichts wird als gelesen markiert.

[Anhänge](attachments.md) · [Tickets anlegen und ändern](ticket-writes.md) ·
[Verknüpfte Assets](links.md)
