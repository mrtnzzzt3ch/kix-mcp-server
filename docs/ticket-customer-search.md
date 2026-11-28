# Tickets nach Kontakt und Organisation suchen (0.18)

`kix_search_tickets` akzeptiert zusätzlich zwei optionale positive Ganzzahlen:

- `contact_id`: exakte aktuelle ContactID am Ticket.
- `organisation_id`: exakte aktuelle OrganisationID am Ticket.

Jeder Filter kann allein oder mit bestehenden Titel-/Nummer-, Queue-, Status-, Besitzer-,
Verantwortlichen- und Zeitfiltern verwendet werden. Neue Bedingungen werden im AND-Zweig
als EQ/NUMERIC übertragen; die Titel-/Ticketnummern-OR-Gruppe bleibt unverändert.
Bestehende Aufrufe ohne diese Argumente behalten ihre Suchform und Antwortprojektion.
Keine Bool-/String-/Float-Koerzierung, 0/negative IDs oder ungeprüfte Rohfilter.

## Direkte Ticketzuordnung statt vermuteter Kundensicht

Die Filter greifen auf die am Ticket gespeicherten Beziehungen. Ein Kontakt kann Mitglied
einer Organisation oder ihr primär zugewiesen sein, während das Ticket keine oder eine
andere Organisation trägt. Daraus wird keine Ticketorganisation abgeleitet. Artikelabsender,
Benutzerkonto, Ersteller und historische Zuordnungen sind ebenfalls keine Ersatzwerte.

Zur Recherche kann eine Organisation separat mit den bestehenden Organisationstools gefunden
und deren interne ID an die Ticketsuche übergeben werden. Die Ticketsuche selbst führt
keine zusätzlichen Kontakt-/Organisationsabfragen, Namensauflösungen oder Mitgliedschafts-
Expansionen durch. Keine zusätzlichen personenbezogenen Antwortfelder und keine Schreibwege.

Berechtigungsabhängig sichtbare Tickets bleiben serverseitig eingeschränkt; eine Kontakt-/
Organisationszuordnung verleiht keinen Ticketzugriff. Keine vollständige Kundensicht oder
atomare Momentaufnahme behaupten. count ist wie bisher nur Seitengröße; limit 1–100/offset>=0.
Positive IDs sind keine Suche nach explizit unzugewiesenen/null Beziehungen. Keine neue
EMPTY-/0-Filtersemantik eingeführt und keine Ticketzuordnung zu Testzwecken geändert.

## Vertrag und Nachweis

Nur bestehendes GET /tickets. Öffentliche Ticket/Contact- und Ticket/Organisation-Suchmodule
belegen numerisches EQ auf st.contact_id und st.organisation_id. Keine neue Route oder
Backendparameternamen geraten. Quellen und Live-Grenzen: [API-Analyse](kix-api-analysis.md),
[Integrationsprüfung](integration-validation.md).

Tests: Einzel-/kombinierte Bedingungen, alte Suchformen unverändert, neue Discovery-
Argumente, strikte Validierung vor Konfiguration/Netzwerk, positive/negative synthetische
Antworten sowie echte STDIO-Discovery/-Aufrufe. Live werden vorhandene Ticketmetadaten nur
zur Auswahl geeigneter IDs gelesen; die eigentlichen Suchaufrufe prüfen ausschließlich Tickets.
Keine echten Namen/Nummern/Kunden-IDs in Test-Fixtures oder Prüfnachweisen speichern.
