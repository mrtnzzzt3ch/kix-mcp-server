# Kontakte und Organisationen

Nur lesen. Anlegen und Ändern gibt es nicht.

| Werkzeug | Liefert |
| --- | --- |
| `kix_search_contacts` | Kontakte nach Namensteil oder Organisations-ID |
| `kix_list_contacts`, `kix_get_contact` | eine Seite, ein Kontakt |
| `kix_get_ticket_contact` | Kontakt und Organisation, die am Ticket eingetragen sind |
| `kix_search_organisations` | Organisationen nach Namensteil oder exakter Nummer |
| `kix_list_organisations`, `kix_get_organisation` | eine Seite, eine Organisation |
| `kix_get_contact_organisations` | Organisationen eines Kontakts |

```text
Welcher Kunde ist an Ticket-ID 42 eingetragen, und welche Tickets hat er noch?
```

## Gut zu wissen

- **Suche nach Vor- oder Nachname**, nicht nach beidem zusammen: „Muster“ findet, „Erika Muster“ oft nicht.
- **Drei verschiedene Zuordnungen:** Organisation am Ticket, Hauptorganisation des Kontakts, weitere
  Mitgliedschaften. Sie können sich unterscheiden und werden nie füreinander eingesetzt.
- `not_assigned` heißt nichts eingetragen, `unknown` heißt KIX hat das Feld nicht geliefert,
  `unavailable` heißt nicht sichtbar oder nicht vorhanden.
- Höchstens 100 je Seite, bei den Organisationen eines Kontakts 20.

## Datenschutz

Ausgegeben werden nur Name, IDs und Gültigkeit, bei Organisationen Name und Nummer. Telefon, Adresse, Login
und Kommentare gibt der Server nie aus.

**E-Mail-Adressen** sind gesperrt und im Desktop-Paket nicht einschaltbar. Ohne Paket setzt du
`KIX_CONTACT_EMAIL_ENABLED=true` in der [Lesekonfiguration](native-installation.md); zusätzlich muss die
Adresse in jeder Anfrage ausdrücklich verlangt werden.
