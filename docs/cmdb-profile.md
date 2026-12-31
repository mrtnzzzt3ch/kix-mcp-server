# CMDB-Profil: Asset-Regeln in einer Datei

Statt vieler Dialogfelder beschreibt eine JSON-Datei, welche Assetfelder Claude lesen und schreiben darf.
Lohnt sich ab mehreren Klassen. Passwörter stehen nicht darin.

**Nicht möglich im Profil:** Kontakte, Verweise auf andere Assets und Gruppen mit Unterfeldern (`#1`)
schreiben. Dafür nimm die [Dialogfelder](settings.md).

## Beispiel

```json
{
  "schema_version": 1,
  "base_url": "https://kix.example.invalid/api/v1",
  "discovery": true,
  "classes": {
    "92": {
      "schema": true,
      "fields": {
        "SectionGeneral.ServiceName": {"read": true, "write": true},
        "SectionGeneral.Criticality": {
          "read": true,
          "list_choices": true,
          "catalog": "ITSM::ConfigItem::Service::Criticality",
          "write": true,
          "item_ids": [71, 72]
        }
      }
    }
  },
  "deployment_state_ids": [16],
  "incident_state_ids": [1]
}
```

| Eintrag | Bedeutung |
| --- | --- |
| `discovery` | Klassen und Status auflisten |
| `schema` | Felder der Klasse anzeigen |
| `read` | Inhalt lesen; bei Auswahlfeldern zusätzlich `list_choices` und `catalog` |
| `identify` | zum [eindeutigen Finden](assets.md#ein-bestimmtes-asset-sicher-finden) verwenden |
| `write` | schreiben; bei Auswahlfeldern zusätzlich `item_ids` |

Die Zahlen und Pfade sind Beispiele. Deine eigenen findest du [so](assets.md#felder-einer-klasse-ansehen).

## Verwenden

1. Datei außerhalb des Programmordners speichern und schützen: `chmod 600 cmdb-profile.json`
2. **Desktop-Paket:** im Feld **Asset-Regeln aus Datei (für Fortgeschrittene)** auswählen und
   alle anderen Assetfelder auf den Standard zurücksetzen. Claude mit ⌘Q neu starten.
3. **Ohne Paket:** im [Startskript](native-installation.md#3-startskript)
   `export KIX_CMDB_PROFILE=/voller/pfad/cmdb-profile.json` ergänzen und die Einträge `KIX_ASSET_…` und
   `KIX_WRITE_ASSET_…` für Felder und Status aus den Dateien entfernen. Vor einer
   [Freigabe](native-installation.md#freigeben) dieselbe Variable auch im Terminal setzen.

Die Adresse im Profil muss zu deiner Verbindung passen. **Bei einem Fehler im Profil startet die Erweiterung
nicht**, auch Lesen geht dann nicht: Feld leeren und neu starten. Die Schalter fürs Schreiben bleiben zusätzlich nötig.

Ohne Paket prüfst du die Datei so:

```sh
"$HOME/apps/kix-mcp-server/.venv/bin/kix-cmdb" check-profile /voller/pfad/cmdb-profile.json
```
