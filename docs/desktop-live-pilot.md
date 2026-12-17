# Erster Desktop-Live-Pilot

**Ziel:** Die neue Installation mit einem vorhandenen KIX-Lesekonto prüfen — ohne neue
Tickets, Assets oder Rechte anzulegen. Die bisherigen KIX-Piloten ersetzen diesen Test
der neuen Installationsstrecke nicht.

## Vor dem Start

Das [Paket installieren](installation.md), ein passendes Lesekonto eintragen und KIX vom Mac
aus erreichbar halten. Benötigt werden keine neuen Passwörter im Chat und kein SSH-Zugang.
Bei bestehender JSON-Einrichtung zuerst [die Umstiegsanleitung](claude-migration.md)
durchführen: privat sichern, alten KIX-Eintrag deaktivieren, andere Einstellungen erhalten.
Dann im Test ausschließlich die neue Erweiterung **KIX Recherche** verwenden.

## Vier Schritte in Claude

Die folgenden Texte kannst du nacheinander in einen neuen Chat kopieren:

1. **„Rufe ausschließlich `server_info` der Erweiterung KIX Recherche auf.“**
   Erwartet: Version 0.27.1, STDIO, deine Kontextkennung, `business_writes: blocked` und
   `kix_connection: not_checked`. Damit ist nur der lokale Server geprüft.
2. **„Rufe `kix_check_connection` auf und nenne die geprüften Bereiche mit ihren Statuswerten.“**
   Erwartet: strukturierte Diagnose. Ein verweigerter Bereich wird getrennt sichtbar;
   HTTP 200 beweist keine vollständigen Objekt- oder Funktionsrechte.
3. **„Lies höchstens fünf Tickets und höchstens fünf Assets. Keine Änderungen ausführen.“**
   Erwartet: Daten oder nachvollziehbar leere Seiten. Gleiche Nummern/IDs sind zwischen
   Systemen nicht automatisch identisch. Fehlende Rechte nicht eigenständig erweitern.
4. **„Rufe ein vorhandenes Ticket oder Asset aus diesen Ergebnissen einzeln ab und
   vergleiche Nummer und Titel beziehungsweise Name mit der Liste.“**
   Erwartet: gebundener Einzelabruf oder ein klarer Fehler. Keine Artikel-/Attribut-
   Zusatzabfragen nötig; diese können eigene Rechte und Profile verlangen.

Ein leerer Bestand ist kein Fehler, liefert aber keinen positiven Einzelobjektnachweis.
Für diesen Fall vorhandene geeignete Daten auswählen, keine Testobjekte stillschweigend anlegen.

## Was wir festhalten

Paketversion, Claude-Version, Kontextkennung, ausgeführte Tools, Ergebnis je Bereich und
aufgetretene Fehler. Keine Passwörter, Tokens, vollständigen Kundendaten oder Rohlogs in
Issues/Repository übernehmen. Ein knapper bereinigter Bericht reicht.

**Erfolg:** Installation, lokaler Start, Verbindung und mindestens ein erlaubter Einzelabruf
sind über diese Erweiterung tatsächlich beobachtet. Andere Objektbereiche bleiben separat
bewertet. Bei TLS-/Proxy-/Rechtefehlern endet der Pilot mit einem konkreten Befund.
Auth und Session-Bereinigung bleiben Nebenwirkungen; Geschäftsschreiboperationen sind im
Desktop-Profil gesperrt.

## Stand des Nachweises

Die automatisierte Paketprüfung validiert das offizielle Manifest-Schema, installiert die
Runtime aus dem entpackten Paket und ruft über echten STDIO-Prozess Discovery/server_info auf.
Sie meldet ausdrücklich keinen KIX-Kontakt. GUI-Installation, sensible Host-Konfiguration
und die obigen KIX-Abrufe müssen zusätzlich in Claude beobachtet werden. Aktueller Nachweis:
[Integrationsprotokoll](integration-validation.md).

## Ergebnis des ersten Betreiberpiloten (29.11.2026)

**Für Ticket- und Asset-Recherche bestanden — vom Nutzer über Claude Desktop bestätigt.**
Paket 0.27.1 läuft im Recherchekontext; Anmeldung und alle fünf begrenzten Listenproben
liefern HTTP 200 mit Daten. Ticket und Asset wurden jeweils über Liste und Einzelabruf
verglichen: ID, Nummer, Titel/Name sowie gemeinsame Statusfelder stimmen überein; keine
Fehler berichtet. Keine zusätzlichen Attribute und keine Geschäftsschreiboperationen.

Die erste falsche API-Adresse und anschließend ein falsch eingegebenes Passwort wurden
lokal korrigiert. Daraus folgt kein nachgewiesener CA-, Rollen- oder Paketfehler.
Kontakte, Organisationen und FAQ-Kategorien sind nur auf Ebene der Diagnose-Listenprobe
bestätigt; eigene Listen-/Detailtools bleiben gesondert zu prüfen. Logout-Erfolg ist durch
die Toolantwort nicht belegt. Kleine Seiten beweisen keinen vollständigen Gesamtbestand.

Quelle und genaue Nachweisgrenze: [Integrationsnachweis](integration-validation.md).

## Desktop-Writer-Test 0.34.0 (17.12.2026)

Auf einem freigegebenen Testsystem im gemeinsamen Modus live bestätigt: Verbindungsdiagnose,
interne Notiz (add_note) und Asset-Feldänderung (update_asset) jeweils mit lokaler Freigabe im
Helfer und Rücklesen. Ticketanlage, Statuswechsel und Assetanlage waren im Writer-Profil
deaktiviert und sind nicht live geprüft. Details:
[Integrationsnachweis](integration-validation.md#live-test-auf-dem-betreiber-testsystem-17122026).
