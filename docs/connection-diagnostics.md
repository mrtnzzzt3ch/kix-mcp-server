# Verbundene Verbindungsdiagnose (0.17)

`kix_check_connection()` ergänzt das weiterhin rein lokale `server_info`. Das neue Werkzeug
lädt die vorhandene Lesekonfiguration erst beim Aufruf, erzeugt eine eigene Session und
prüft fünf feste Sammlungs-Endpunkte mit limit 1 / offset 0 und jeweils ausschließlich der ID:

| Bereich | GET | fields |
| --- | --- | --- |
| Tickets | /tickets | Ticket.TicketID |
| Assets | /cmdb/configitems | ConfigItem.ConfigItemID |
| Kontakte | /contacts | Contact.ID |
| Organisationen | /organisations | Organisation.ID |
| FAQ-Kategorien | /system/faq/categories | FAQCategory.ID |

Keine IDs, Namen oder Inhalte werden aus der Probe zurückgegeben. Ausgabe nur API-Hostname
(keine Zugangsdaten, URL-Parameter oder Passwörter), aggregierter Status und Endpunktergebnisse.
Keine frei wählbaren Pfade, Includes, Rohfilter, Schreibtests oder automatische Reparaturen.
Maximal sieben HTTP-Requests: Anmeldung, fünf GETs, Logout. Kein Netzwerk beim Import,
Serverstart oder lokalen server_info-Aufruf. Keine zusätzliche Konfiguration erforderlich.

## Aussagegrenzen

HTTP 200 mit gültiger leeren/Ein-Element-ID-Liste ergibt endpoint_ok. sample_available meldet
nur, ob die sichtbare Seite einen formal gültigen ID-Datensatz enthält; dessen ID bleibt
privat. Dies beweist weder Einzelobjektzugriff noch Rechte auf alle Funktionen, Daten,
Klassen/Queues oder den Gesamtbestand. Ein leerer Bestand ist kein Verbindungsfehler und
kein allgemeiner Beweis fehlender Rechte. Keine Zugriffsgarantie aus Authentifizierung ableiten.

Je Endpunkt:

- not_checked: nicht geprüft, etwa nach Fehler bei Anmeldung, Zeitbudget oder Sessionverlust.
- endpoint_ok: 200 und formal gültige ID-Liste bis 1 Eintrag.
- forbidden: 403; kann auch vom Proxy stammen und ist kein automatischer Rollenbefund.
- not_available: 404; nicht gefunden oder nicht sichtbar, keine sichere Nichtexistenzdiagnose.
- authentication_failed: 401 während der Probe; weitere Endpunkte werden nicht abgefragt.
- invalid_response: 200 mit unerwartetem Format/ID/Seitengröße; kein Rohpayload ausgegeben.
- error: anderer kontrollierter HTTP-/Transport-/JSON-Fehler.
- deadline_exceeded: gemeinsames Probenbudget aufgebraucht, verbleibende Endpunkte not_checked.

Gesamtstatus ok bedeutet nur, dass alle fünf Proben endpoint_ok waren. partial enthält
verweigerte/fehlende/ungültige/fehlgeschlagene Proben; andere Endpunkte werden weiter geprüft.
Ein 401 stoppt den Lauf mit authentication_failed. Fehlende/ungültige lokale Konfiguration
liefert configuration_invalid ohne Netzwerk; fehlgeschlagene Anmeldung/Verbindung liefert
connection_failed mit kontrollierter Meldung und ungeprüften Endpunkten.

authenticated=true beschreibt die während der Proben etablierte Session und das Fehlen eines
beobachteten 401, nicht eine nach dem Logout weiterhin aktive Anmeldung. Logoutfehler werden
kontrolliert auf STDERR gewarnt und als `session_cleanup_failed` gemeldet; authenticated ist kein Cleanup-Nachweis.

Die fünf GETs teilen ein kooperatives 30-Sekunden-Budget. Auth und Logout verwenden weiterhin
die konfigurierten einzelnen HTTP-Timeouts außerhalb dieses Budgets. Keine harte Gesamtzeit-
oder Snapshotgarantie; DNS-/TLS-/Routingfehler werden redigiert, nicht mit Rohfehlern ausgegeben.
Der Server kann trotz limit 1 intern mehr Daten aufbereiten; Response-Größenlimit gilt weiterhin.

## Ersteinrichtung prüfen ab v0.36

`kix-cmdb check-setup` fasst die optionale CMDB-Profilprüfung und einen echten lokalen
STDIO-Start zusammen. Mit `--live` prüft der gestartete Prozess zusätzlich die vorhandene
Lesekonfiguration. Eine HTTP-403-Antwort mit HTML-Medientyp erzeugt einen Hinweis auf
einen möglichen Reverse-Proxy oder WAF als Ursache. Der Inhalt der Antwort wird für
diese Klassifizierung weder gelesen noch ausgegeben. Ein Rollenbefund folgt daraus
erst nach separater Prüfung. [Einrichtungscheck](native-installation.md#erster-einrichtungscheck)

## Bewusst nicht geprüft

FAQ-Artikel können beim GET Legacy-Nummern verändern und werden unabhängig von ihrer lokalen
Aktivierung nie abgefragt. Links benötigen eine gebundene, separat geprüfte Quelle und werden
nicht ungebunden als Funktionsprobe verwendet. Keine Detailobjekte, Schreibpfade, neuen
Berechtigungen, Rollenlisten oder Administratorfunktionen. not_probed nennt diese Grenzen.

Berechtigungsprobleme bei Bedarf gesammelt anhand der vorhandenen Rollen und tatsächlichen
Pfad-/Objektrechte bearbeiten. 403 allein rechtfertigt keine Adminrolle, Wildcard oder neue
Schreibberechtigung; Reverse-Proxy-/Netzkonfiguration kann ebenfalls die Ursache sein.

## Tests und Integration

MockTransport-Tests prüfen einen einzigen Login/Logout, alle festen Pfade/Felder, leere Seiten,
Datenschutz, ungültige IDs/Antworten, partielle Fehler, Sessionverlust, Budgetabbruch und
Fehlerredaktion. Discovery und Tool-Aufrufe plus echter STDIO-Prozess separat geprüft.
`server_info` bleibt unverändert lokal. Endpunkte sind aus vorherigen Releases öffentlich
belegt; dies führt keine neue KIX-API-Route ein und garantiert keine universelle Edition.

Quellen/Status: [API-Analyse](kix-api-analysis.md),
[Integrationsnachweis](integration-validation.md).
