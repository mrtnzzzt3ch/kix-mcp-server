# 0.6: Kontrollierte KIX-Testdatenerzeugung

Status: vom Nutzer freigegeben; lokal implementiert und geprüft. Drei-Ticket-Live-Pilot und Wiederaufnahme inzwischen erfolgreich geprüft; Grenzen in integration-validation.md.

## Ziel und Freigabe

Der Nutzer hat den Einstieg in die kontrollierte Testdatenerzeugung ausdrücklich freigegeben.
Ziel ist ein reproduzierbarer Bestand für Suche, Pagination und spätere Schreibfunktionen.
Die bestehenden sieben MCP-Werkzeuge und der Lesebenutzer bleiben unverändert. Der erste
Schreibzugang ist ein separat aufrufbares lokales CLI, kein automatisch verfügbares MCP-Tool.

Die Freigabe wird als Erlaubnis für dieses Vorhaben festgehalten, nicht als unbeschränkte
Erlaubnis für Mengen, beliebige Zielsysteme, Löschungen oder Änderungen bestehender Tickets.

## Empfohlener Pilot

Drei neue, eindeutig als synthetisch gekennzeichnete Tickets mit je einem internen
Klartextartikel. Identische, ausdrücklich gewählte Queue/Status/Priorität/Typ-Zuordnung;
keine erfundenen IDs, Klarnamen oder realen Kunden-/Maildaten. Die hierfür nötigen IDs,
Artikelkanal und Absendertyp müssen vor Apply an der Zielinstallation verifiziert sein.
Verschiedene Zuordnungen und weitere Artikelseiten folgen erst nach erfolgreichem Pilot.

Keine bestehenden Tickets ändern, keine Ticketlöschung, keine Attachments, keine E-Mails,
keine Kontakt-/Benutzer-/Rollenanlage und keine globalen Konfigurationsänderungen durch das CLI.
Erstellungszeiten werden nicht zurückdatiert: Der belegte Ticketanlagevertrag erlaubt dies
nicht. Zeitgrenzen und historische Bestände werden weiterhin mit Mocks geprüft.

## Bedienablauf

1. Offline-Planung: synthetische Titel/Artikel aus stabiler Run-ID erzeugen; Standardmenge 3,
   harte anfängliche Obergrenze 20. Ausgabe zeigt Menge, Zuordnungen und Operationen.
   Ohne Apply gibt es keine Anmeldung und keinerlei KIX-Verbindung.
2. Lokale Plan-Datei enthält nur synthetische Payloads, Zielbindung und Formatversion,
   keine Passwörter/Tokens. Unbekannte Felder und unpassende Zielbindung werden abgewiesen.
3. Apply lädt einen getrennten Schreibzugang aus lokaler, ignorierter Konfiguration.
   Ziel und geprüfte Plan-Prüfsumme müssen ausdrücklich angegeben werden. Kein Rückgriff auf
   die Zugangsdaten des MCP-Lesebenutzers, kein automatisches Erhöhen von Berechtigungen.
4. Vor der ersten Anlage ist die Benachrichtigungs-/Automatisierungsgrenze der konkreten
   Testinstanz nachzuweisen. Der Plan vermerkt diesen offenen Nachweis; eine bloße Checkbox
   oder `.invalid`-Adresse beweist keine Isolation.
5. Seriell anlegen, Ergebnis-IDs lokal protokollieren und lesend rückprüfen. Nach dem ersten
   Fehler abbrechen, bereits erfolgreiche Anlagen nennen; kein automatisches Rollback.

## API-Vertrag und Seiteneffekte

Geplante einzige neue Geschäftsschreiboperation: POST /tickets mit Ticket.Articles.
Anmeldung und eigene Session-Bereinigung bleiben wie bisher gesonderte Nebenwirkungen.
Artikel sind CustomerVisible=0, DoNotSendEmail=1 und NoAgentNotify=1, mit belegtem internem
Kanal und Absendertyp. Diese Felder sind Maßnahmen am Artikel, keine Garantie gegen sämtliche
Ticket-Ereignisse, Jobs oder kundenspezifische Automatisierungen.

Die Ticketanlage löst TicketCreate aus. Ein möglicherweise erst nach Ticketanlage scheiternder
Artikel kann einen Teilzustand hinterlassen. HTTP-Fehler, Timeout und Verbindungsabbruch sind
somit nicht pauschal gleichbedeutend mit "nichts angelegt".

Quellenstand: kix-backend b048c26e3e569bcbecd35b221663ff79c83506ef; Details in kix-api-analysis.md.
Live-Verfügbarkeit der Schreibverträge ist noch nicht geprüft.

## Duplikate und Wiederaufnahme

Run-ID und laufende Nummer ergeben eindeutige synthetische Titel. Vor jedem POST wird lesend
nach dem Marker gesucht und exakt verglichen. Mehrdeutige oder unvollständige Suchergebnisse
führen zum Abbruch. Ein lokales Journal wird vor jedem POST als "ausstehend" geschrieben und
nach bestätigtem Ergebnis um die Ticket-ID ergänzt. Journal enthält keine Secrets und liegt
in einem ignorierten Verzeichnis mit restriktiven Dateirechten.

Ein lokaler exklusiver Lock verhindert zwei gleichzeitige Apply-Prozesse desselben Journals.
Dies ist keine verteilte Idempotenzgarantie. Andere Rechner und manuelle Eingriffe können
weiterhin konkurrieren. Es wird deshalb niemals automatisch ein POST wiederholt. Unklare
Ergebnisse blockieren den Lauf, bis die Anlage lesend eindeutig zugeordnet werden kann.

## Architektur

- models/: strikte Plan-, Payload- und Journalmodelle, synthetische Inhalte begrenzt.
- api/: separater Writer mit festem POST-/GET-Vertrag; vorhandene HTTP-Grenzen weiterverwenden.
- auth/: vorhandene Session-Operationen, getrennte Zugangskonfiguration.
- config.py: eigenständige lokale Schreibkonfiguration; niemals im Import/Serverstart laden.
- seed CLI: Offline-Planung, explizites Apply und Ergebnisbericht. Kein freier HTTP-Client.
- tools/: unverändert lesend; keine neuen schreibenden MCP-Tools in diesem Paket.

## Prüfung und Abnahme

Tests ausschließlich mit synthetischen Daten und lokalem MockTransport. Vor Implementierung
Tests für Offline-Planung ohne Netz, Mengen-/Feld-/Zielprüfung, Secret-Redaktion, erlaubte
Methoden, falsche Zugangskonfiguration, Vorschau ohne Auth, Duplikate, konkurrierende Läufe,
Timeout nach möglicher Anlage, Teilfehler, Journal-Fortsetzung und Session-Cleanup.
Vorhandene Discovery-/STDIO-Tests und alle sieben Werkzeuge müssen weiter bestehen.
Abschluss mit den in AGENTS.md festgelegten Prüfungen und unabhängigem Code-Review.

Der Live-Pilot umfasst exakt drei Tickets und drei Artikel auf der ausdrücklich gewählten
Testinstanz. Er benötigt den getrennten Schreibzugang und den Nachweis der beschriebenen
Nebenwirkungsgrenze. Kein automatisches Hochskalieren; größere Mengen werden anhand des
Pilotberichts konkret geplant. Unit-Tests verwenden den Live-Bestand niemals.

## Alternativen und Gegenargumente

Nur Mock-Daten wären schneller und ohne KIX-Nebenwirkungen; sie reichen für große
algorithmische Grenzfälle, belegen aber keine echte API-Integration. Sofort schreibende
MCP-Tools würden schneller interaktiv nutzbar, vergrößern jedoch den Freigabeumfang und
erschweren die Trennung zwischen Testaufbau und Agentenaktionen. Empfohlen bleibt deshalb
zuerst das begrenzte CLI mit Pilot, danach gesondert entworfene Schreibwerkzeuge.

## Offene Angaben vor einem Live-Apply

- Getrennter Schreibbenutzer und lokal verfügbare Zugangskonfiguration.
- Verifizierte Zuordnungen, interner Kanal und Absendertyp der Testinstanz.
- Nachgewiesene Begrenzung von Mail-/Automatisierungsnebenwirkungen.

Diese Angaben blockieren nur Live-Apply, nicht Offline-Planung und Mock-Implementierung.
