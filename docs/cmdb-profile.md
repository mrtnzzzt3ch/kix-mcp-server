# Gemeinsames CMDB-Profil

Ein privates JSON-Profil beschreibt Klassen, Feldpfade und Katalogbindungen für genau eine
KIX-API-Adresse. Zugangsdaten, Funktionsschalter und die Freigabe konkreter Vorschläge werden
weiter separat verwaltet. Ohne Profilauswahl gilt die bisherige Konfiguration.

## Datei und lokale Prüfung

Datei mit Modus `0600` außerhalb des Repositorys ablegen. Die folgenden IDs, Pfade und der
Katalogname sind synthetisch und müssen anhand der Zielinstanz geprüft werden.

```json
{
  "schema_version": 1,
  "base_url": "https://kix.example.invalid/api/v1",
  "discovery": true,
  "classes": {
    "4": {
      "schema": true,
      "fields": {
        "General.Serial": {"identify": true},
        "General.Model": {"read": true, "write": true},
        "General.Category": {
          "read": true,
          "list_choices": true,
          "catalog": "Example::Category",
          "write": true,
          "item_ids": [11]
        }
      }
    }
  },
  "deployment_state_ids": [16],
  "incident_state_ids": [1]
}
```

- `discovery` erlaubt die festen CMDB-Kataloge. `schema` schaltet die Schemaansicht frei
  (die bestehende Schemaansicht über erlaubte Lesefelder ist ebenfalls verfügbar).
- `identify`, `read` und `write` gewähren jeweils nur die bezeichnete Nutzung.
  Für einen lesbaren Katalogwert braucht der Reader auch die explizite Katalogfreigabe
  `list_choices`. Katalogschreiben braucht zusätzlich `write` und zulässige `item_ids`.
- Beide Statuslisten gelten für Asset-Writer. Schreiboperationen bleiben separat
  zu aktivieren. Vor einem Wechsel offene Vorgänge prüfen und dieselbe Ablage verwenden.

Lokal mit dem installierten Core ausführen:

```sh
kix-cmdb check-profile /absoluter/pfad/cmdb-profile.json
```

Exitcode 0 meldet ein gültiges Schema und die Zahl der Klassen. Fehler liefern Exitcode 2.
Die Prüfung liest nur die lokale Datei. KIX-Rechte, Schema der Zielinstanz und
tatsächliche Host-Integration werden separat geprüft.

## Claude Desktop

Im gemeinsamen Paket **Gemeinsames CMDB-Profil** wählen, die alten CMDB-Felder auf Standard
lassen. Ein altes Betreiberprofil mit reinen Ticketregeln kann weiter ausgewählt werden.
Ein altes Profil mit CMDB-Schreibregeln und das gemeinsame Profil dürfen nicht gleichzeitig
die Asset-Policy bestimmen. Ticketregeln bleiben unabhängig. Die API-Adresse im Dialog muss zum Profil passen.
Nach Änderung vollständig neu starten. Vorhandene Installationen können beim bisherigen
Formular oder der bisherigen Betreiberprofildatei bleiben.

## Native Einrichtung unter Linux und macOS

Im bestehenden STDIO-Launcher die Prozessvariable `KIX_CMDB_PROFILE` auf den absoluten
Dateipfad setzen. Für separate lokale Asset-Freigaben dieselbe Variable und wie bisher
denselben Arbeitsordner nutzen. Legacy-`.env` und `.env.write` liefern weiterhin ihre
jeweiligen Zugangsdaten und Opt-ins. Bei Profilwahl die bisherigen CMDB-Allowlist-Variablen
weglassen. Der native Pfad gilt für die Standardkonfiguration mit diesen getrennten Dateien;
private reine Dateirecherchekontexte führen weiterhin ihre eigene Leserpolicy.
Ein Profil mit unpassender Zieladresse wird abgewiesen. Der Linux-STDIO-Pfad setzt keine
Claude-Desktop-Installation voraus. [Native Anleitung](native-installation.md).
