# Getrennte Recherchekontexte0.26

Ein Recherchekontext bindet einen MCP-Prozess an genau ein privates Konfigurationsverzeichnis.
Es gibt keinen Kontext-/Kontowechsel als Toolargument. Für verschiedene Kunden/Sicherheits-
kontexte separate Prozesse beziehungsweise Claude-Servereinträge verwenden. Ohne Opt-in
bleiben bisherige Konfiguration, Toolmenge, Pläne und Schreibschutz unverändert.

## Einrichtung mit synthetischen Platzhaltern

KIX_MCP_CONTEXT_DIR ist eine **Prozessvariable**, nicht Teil einer .env-Datei. Sie bezeichnet
einen vorhandenen absoluten privaten Ordner. Dessen letzter Name ist die technische
Kontextkennung:1–64 kleine ASCII-Buchstaben/Ziffern/Unterstriche/Bindestriche, erstes Zeichen
Buchstabe/Ziffer. Keine Leerzeichen, Pfadkomponenten oder automatische Kundenzuordnung.

Beispiel am Repositoryroot, bewusst ohne echte Zugangsdaten:

```sh
mkdir -m 700 -p .kix-contexts
mkdir -m 700 .kix-contexts/customer-a
cat > .kix-contexts/customer-a/reader.env <<'ENV'
KIX_BASE_URL=https://kix-customer-a.example.invalid/api/v1
KIX_USERNAME=customer-a-reader
KIX_PASSWORD=
KIX_TIMEOUT=15
KIX_CONTACT_EMAIL_ENABLED=false
ENV
chmod 600 .kix-contexts/customer-a/reader.env
```

Ordner dürfen zuvor nicht existieren, sonst Rechte vor Benutzung lokal prüfen. Die Datei
lokal ausfüllen, keine Passwörter im Chat/Launcher/Repository. Platzhalter sind absichtlich
nicht betriebsfähig; kein Konto oder reales Profil wird durch die Entwicklung angelegt.
.kix-contexts/ und reader.env sind ignoriert. Nicht vorhandene Kontexte werden nicht automatisch
angelegt, alte Dateien/Pläne nicht kopiert oder verschoben. Bei Systempfad-Symlinks den
tatsächlichen absoluten Pfad verwenden; keine Symlinkkomponente ist zulässig.

Start mit absoluten Pfaden der eigenen Installation:

```sh
KIX_MCP_CONTEXT_DIR=/absolute/path/.kix-contexts/customer-a \
KIX_MCP_MODULES='["tickets","contacts","organisations","assets"]' \
uv run --frozen --no-dev kix-mcp-server
```

In Claude Desktop unterschiedliche Servereinträge mit eigenem env verwenden. Nur diesen
Ausschnitt in den jeweiligen bestehenden Eintrag integrieren, vorhandene Einstellungen erhalten:

```json
"env": {
  "KIX_MCP_CONTEXT_DIR": "/absolute/path/.kix-contexts/customer-a",
  "KIX_MCP_MODULES": "[\"tickets\",\"contacts\",\"organisations\",\"assets\"]"
}
```

Nach Änderung der Auswahl den MCP-Prozess neu starten. Erste Nutzung bindet die Auswahl
prozessweit; spätere Environmentänderung kann nicht auf einen anderen Ordner umschalten.
Auch ein zunächst im Legacybetrieb gestarteter Prozess wechselt nicht nachträglich in einen
Kontext. Das ist keine Konfigurationsdatei mit mehreren frei wählbaren Konten.

## Dateiquelle und lokale Diagnose

Aktiv wird ausschließlich reader.env dieses Ordners gelesen, lazy beim Tool-Aufruf.
CWD-.env, geerbte KIX-Zugangsdaten/Feldfreigaben, init-/env_file-/Secretfile-Overrides oder
Variableninterpolation werden nicht verwendet. ${NAME} bleibt ein wörtlicher Wert; kein
Shell-/Python-/Konfigurationscode wird ausgeführt. Defaults wie Timeout15 und ausgeschaltete
E-Mail-Projektion sind feste Modellwerte, kein Rückfall auf eine andere Konfiguration.

Erlaubte Dateischlüssel:

| Schlüssel | Zweck |
| --- | --- |
| KIX_BASE_URL | HTTPS-KIX-API-URL, ausschließlich /api/v1 wie bisher |
| KIX_USERNAME | Separates Leserlogin |
| KIX_PASSWORD | Passwort ausschließlich lokal |
| KIX_TIMEOUT | Begrenztes Timeout1–60 Sekunden |
| KIX_ASSET_FIELDS | Bestehendes JSON-Feldprofil pro real verifizierter Klasse |
| KIX_CONTACT_EMAIL_ENABLED | Optional; E-Mail zusätzlich pro Aufruf explizit anfordern |

Keine anderen Schlüssel. Fehlende/zu offene/fremde Dateien, Symlinks, Nicht-Dateien,
Syntaxfehler, doppelte Schlüssel oder Zuweisungen ohne Wert blockieren vor Auth. Höchstens
65536 Bytes/UTF8. Fehler werden redigiert. Verzeichnis und Datei gehören dem aktuellen
Benutzer und dürfen keine Gruppen-/Anderenrechte haben;0700/0600 sind die empfohlenen
Einrichtungsmodi. Keine Prüfung aller ACL-/Host-Sicherheitsmechanismen oder atomare Sperre
gegen Änderungen durch den lokalen Dateieigentümer behauptet.

Start und server_info öffnen **keine Leserdatei**. Im aktiven Modus ergänzt die lokale
Diagnose nur:

```json
"context": {"context_id":"customer-a","mode":"research","business_writes":"blocked"}
```

Keine Pfade, Hosts, Logins oder Secrets. ready bedeutet weiterhin nur lokale Ausführung.
Bei ungültigem Verzeichnis: bereinigter STDERR-Fehler, Exit2 vor Transport. Die Diagnose
ist kein Beleg für eine vollständige Leserdatei, richtige Zugangsdaten oder Kundenrechte.
Kontext-ID ist eine lokale Kennung, kein kryptographischer Herkunfts-/Zielnachweis und
nicht global auf Eindeutigkeit geprüft. Clienteinträge unverwechselbar benennen und Ergebnisse
unter ihrer jeweiligen MCP-Verbindung auswerten; eine technische Kennung allein genügt nicht.

Die Werte der Leserdatei werden pro Settingsabruf neu validiert, zum Beispiel für eine lokale
Passwortrotation. Das ist keine atomare Momentaufnahme über mehrere Settings-/API-Abrufe.
Ein Betreiber kann seine eigene Datei verändern; KIX-Ziel/Login/Kundenbindung werden nicht
aus dem Ordnernamen abgeleitet oder unabhängig bestätigt. Für einen anderen Kunden einen
neuen Kontext/Prozess verwenden und bestehende Profile nicht still umwidmen.

## Konservative Operationsgrenze

Im Kontextmodus sind sämtliche bisherigen Ticket-/Asset-Schreibvorbereitungen und -ausführungen,
Writer-/Seed-Konfigurationen sowie Seed-Apply gesperrt, selbst bei geerbten enabled-Flags.
FAQ-Artikel und Anhangsmetadaten bleiben hier wegen bekannter GET-Migrationen ebenfalls
vor Auth gesperrt. FAQ-Kategorien und die feste Endpunktdiagnose bleiben verfügbar.
Die Modulauswahl kann diese Grenze nicht aufheben; [Module](modules.md) beeinflussen nur Toolverfügbarkeit.

Offline-Seedplanung ist weiterhin offline; sie ist keine kontextgebundene Schreibfreigabe.
Legacy-Schreibbetrieb bleibt außerhalb dieses neuen Modus unverändert an seine bisherigen
Opt-ins und konkreten Freigaben gebunden. Keine neuen Write-Stateverzeichnisse, keine
Migration vorhandener Approvals/Pending oder Erlaubnis, unklare Ergebnisse mit einem neuen
Kontext zu umgehen. Kontextmodus dient gerade nicht als Ersatzweg für einen blockierten Write.
Auth/Logout erzeugen/beenden weiterhin eigene Sessions; keine globale Nebenwirkungsfreiheit.

## Organisationen, Kontakte und Kundennetze

Ticketorganisation, Kontaktprimärorganisation und weitere Mitgliedschaften sind getrennte
Beziehungen. Kontaktmitgliedschaft beweist weder Ticketzuordnung noch Zugriff auf alle
Kundendaten. Gleiche Objekt-IDs oder Nummern in verschiedenen Kontexten sind keine gemeinsame
Identität; API-Ziel und ausgewählten Kontext als Herkunft mitführen. Namen, IP-Adressen oder
überlappende Kundennetze begründen keine automatische Asset-/Kontakt-/Organisationszuordnung.

403/404 eines einzeln aufgelösten Objekts bleiben unavailable mit seiner ID;401/Transport-/
Datenfehler dürfen keine scheinbar vollständige Kundenansicht liefern. Organisationsfilter
bleiben Suchbedingungen, keine Sicherheitsgrenze. Asset-Kundenfelder sind klassen-/
installationsabhängig; keine allgemeine OrganisationID-Assetbindung erfunden.
Kontakt-/Organisationsanlage, Dubletten-/ERP-Abgleich und Netzwerksammlung sind damit nicht
implementiert oder freigegeben. Externe Anwendungen bleiben außerhalb des Servers.

**Relevantes Gegenargument:** Getrennte lokale Konfigurationen begrenzen nicht automatisch
die Datenrechte eines zu weit berechtigten KIX-Kontos. Echte Sichtbarkeit/Isolation muss
KIX-seitig an der jeweiligen Installation geprüft werden; falls dort nicht ausreichend
abbildbar, ist eine stärkere Betriebsgrenze erforderlich. Geteilte lokale Unixkonten und
beliebige Python-/Shellrechte sind ebenfalls keine voneinander isolierten Kunden-Sandboxes.
Diese Etappe verhindert Konfigurationsfallbacks und impliziten Prozesswechsel, behauptet
aber keine geprüfte KIX-Mandantenfähigkeit oder Zugriffe in Kundennetze.

## Nachweis und folgende Etappe

Synthetische Zwei-Kunden-MCP-Abläufe mit identischen Objekt-IDs/KIX-Host, unterschiedlichen
Konten/Policies und absichtlich falscher globaler/CWD-Konfiguration bestanden. Ticketorg1,
Kontaktprimärorg2 und gesperrte Mitgliedschaft3 bleiben getrennt;401 wird als Fehler behandelt.
E-Mail-/Attributprofile sind dateibezogen, unerwartete persönliche Antwortfelder werden wie
bisher verworfen. Alle Writer-/Legacy-GET-Grenzen, private Dateien, redigierter Start und
STDIO-Diagnose ohne Readerdatei geprüft. Keine echten Kundenprofile, Rollen oder Live-Abfragen.

Nächste Etappe: bequemere Installation mit getrennten Konfigurations-/Datenpfaden und
Desktop-Bundle. Schreibfähige Kundenkontexte benötigen zuvor eine eigene Bindungs-/
Pending-/Migrationslösung; keine automatische Aktivierung aus diesem Recherchemodus ableiten.
