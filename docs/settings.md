# Alle Felder des Paketdialogs

Zum Nachschlagen. Zum Lesen brauchst du nur die ersten vier, zum Schreiben führt dich
[Schreiben einrichten](write-setup.md) durch die richtigen.

Zu finden in Claude unter **Einstellungen → Desktop-App → Erweiterungen → KIX**. Nach jeder Änderung
speichern, Claude mit **⌘Q** beenden und neu öffnen.

Heißen die Felder bei dir anders? Bis Version 0.41.0 gelten [ältere Namen](#ältere-feldnamen).

**Schreibweise:** Es gibt zwei Formen. Einfache Listen sind Zahlen mit Komma (`1,2`). Felder mit Klammern sind
JSON: Beispiel übernehmen, nur Zahlen und Pfade ersetzen, gerade Anführungszeichen lassen. Kein Semikolon am
Ende.

## Verbindung

| Feld | Eintragen |
| --- | --- |
| Kurzname der Leseverbindung | normalerweise `desktop` lassen |
| KIX-API-Adresse | `https://…/api/v1` |
| KIX-Lesekonto, Passwort des Lesekontos | das Konto mit der Rolle „MCP Lesen“ |

## Mehr von Assets lesen

Ohne diese Felder siehst du von Assets nur Nummer, Name, Klasse und Status.
[Erklärung mit Beispielen](assets.md#mehr-felder-lesen)

| Feld | Beispiel | Standard |
| --- | --- | --- |
| Assets: Klassen und Status auflisten | an | aus |
| Assets: Klassen, deren Felder aufgelistet werden dürfen | `[4]` | `[]` |
| Assets: Felder, die gelesen werden dürfen | `{"4":["SectionGeneral.Model"]}` | `{}` |
| Assets: Felder zum Wiederfinden | `{"4":["SectionHardware.SerialNumber"]}` | `{}` |
| Assets: Auswahllisten, die gelesen werden dürfen | `{"92":{"SectionGeneral.Criticality":"ITSM::ConfigItem::Service::Criticality"}}` | `{}` |

## Schreiben: Zugang und Schalter

| Feld | Eintragen |
| --- | --- |
| Änderungen aktivieren (optional) | Hauptschalter, Standard aus |
| Kurzname der Schreibverbindung | `writer`; danach nicht mehr ändern, sonst passen offene Vorgänge nicht mehr |
| KIX-Schreibkonto, Passwort des Schreibkontos | das Konto mit beiden Rollen |
| … erlauben (acht Schalter) | nur einschalten, was du brauchst |

## Schreiben: Grenzen für Tickets

IDs mit Komma trennen. Platzhalter wie `*` gibt es nicht.

| Feld | Bedeutung |
| --- | --- |
| Notizkanal-ID, Agent-Absendertyp-ID | je eine Zahl, [im Auslieferungsstand `1` und `1`](write-setup.md#2-ids-herausfinden) |
| Erlaubte Queue-, Ausgangsstatus-, Prioritäts-, Tickettyp-IDs | **welche Tickets** angefasst werden dürfen |
| Erlaubte Zielstatus-IDs | **wohin** der Status wechseln darf |
| Erlaubte Ziel-Queues, Erlaubte Ziel-Prioritäten, Erlaubte Ziel-Tickettypen | **wohin** diese Felder wechseln dürfen; leer = gesperrt |
| Erlaubte Ziel-Besitzer (Benutzer-IDs), Erlaubte Ziel-Verantwortliche (Benutzer-IDs) | **wer** zugewiesen werden darf; Benutzer 1 wird immer abgelehnt |

## Schreiben: Grenzen für Assets und Verknüpfungen

| Feld | Beispiel |
| --- | --- |
| Assets: Felder, die geändert werden dürfen | `4:SectionGeneral.Model,SectionGeneral.Vendor;5:SectionGeneral.Model` |
| Erlaubte Asset-Einsatzstatus-IDs, Asset-Vorfallsstatus-IDs | `16` und `1` |
| Assets: Auswahlwerte, die eingetragen werden dürfen | `{"92":{"SectionGeneral.Criticality":{"catalog_class":"ITSM::ConfigItem::Service::Criticality","item_ids":[71,72]}}}` |
| Assets: Kontakte, die eingetragen werden dürfen | `{"4":{"SectionGeneral.AssignedContact":{"contact_ids":[42,43]}}}` |
| Assets: Verweise, die eingetragen werden dürfen | `{"4":{"SectionGeneral.Location":{"class_ids":[7,8]}}}` |
| Erlaubte Verknüpfungstypen | `ConfigItem-ConfigItem:DependsOn; Ticket-ConfigItem:Normal` |

Die drei JSON-Felder ergänzen **Assets: Felder, die geändert werden dürfen**: Jeder Pfad muss auch dort stehen.
[Erklärung](asset-writes.md#auswahlwerte-kontakte-und-verweise)

## Regeln aus einer Datei

Bei vielen Regeln ist eine Datei übersichtlicher als der Dialog. Beide Dateien enthalten keine
Passwörter und müssen nur für dich lesbar sein (`chmod 600`).

| Feld | Datei enthält | Diese Dialogfelder bleiben dann leer |
| --- | --- | --- |
| Asset-Regeln aus Datei (für Fortgeschrittene) | [Lese- und Schreibregeln für Assets](cmdb-profile.md) | alle Assetfelder |
| Schreibregeln aus Datei (für Fortgeschrittene) | alle Schreibregeln | alle Schreibgrenzen |

**Datei und Dialogfelder nie mischen:**

| Fehler | Folge |
| --- | --- |
| Betreiberprofil fehlerhaft oder mit Schreibgrenzen gemischt | alle Schreibfunktionen gesperrt, Lesen geht weiter; `kix_writer_info` nennt den Grund unter `configuration_errors` |
| CMDB-Profil fehlerhaft, mit Assetfeldern gemischt, nicht geschützt oder mit falscher Adresse | **die Erweiterung startet nicht, auch Lesen geht nicht**; Feld leeren und Claude neu starten |

`policy_source` zeigt, woher die Schreibregeln kommen: `dialog` oder `profile_file` (Betreiberprofil). Die
Schalter im Dialog gelten immer zusätzlich.

### Aufbau des Betreiberprofils

```json
{
  "schema_version": 1,
  "context_id": "writer",
  "base_url": "https://kix.example.invalid/api/v1",
  "writer_login": "example-writer",
  "operations": ["add_note", "create_asset"],
  "ticket": {
    "note_channel_id": 1,
    "agent_sender_type_id": 1,
    "allowed_queue_ids": [1],
    "allowed_state_ids": [1, 2],
    "allowed_priority_ids": [3],
    "allowed_type_ids": [1]
  },
  "asset": {
    "fields": {"4": ["SectionGeneral.Vendor"]},
    "deployment_state_ids": [16],
    "incident_state_ids": [1]
  }
}
```

`context_id`, Adresse und Konto müssen zum Dialog passen. Weitere Einträge nach Bedarf:

| Dialogfeld | Eintrag in der Datei |
| --- | --- |
| Schalter | `operations`: `create_ticket`, `add_note`, `set_state`, `set_fields`, `create_asset`, `update_asset`, `create_link`, `remove_link` |
| Zielstatus | in `ticket`: `allowed_target_state_ids` |
| Ziel-Queues, -Prioritäten, -Tickettypen, -Besitzer, -Verantwortliche | in `ticket`: `allowed_target_queue_ids`, `allowed_target_priority_ids`, `allowed_target_type_ids`, `allowed_target_owner_ids`, `allowed_target_responsible_ids` |
| Auswahlwerte, Kontakte, Verweise | in `asset`: `choice_fields`, `contact_fields`, `reference_fields`, gleiches JSON wie im Dialog |
| Verknüpfungstypen | `"link": {"link_types": {"ConfigItem-ConfigItem": ["DependsOn"]}}` |

## Ältere Feldnamen

Nur die Beschriftung ist neu. Bedeutung und deine Eingaben bleiben gleich.

| Bis 0.41.0 | Heute |
| --- | --- |
| Kennung dieser Verbindung | Kurzname der Leseverbindung |
| KIX API-Adresse | KIX-API-Adresse |
| Schreibkontext | Kurzname der Schreibverbindung |
| Separates Schreibkonto | KIX-Schreibkonto |
| Gemeinsames CMDB-Profil | Asset-Regeln aus Datei (für Fortgeschrittene) |
| Vorhandenes Betreiberprofil (Experten/Umstieg) | Schreibregeln aus Datei (für Fortgeschrittene) |
| CMDB-Kataloge lesend erkunden | Assets: Klassen und Status auflisten |
| Klassenschemata lesend freigeben | Assets: Klassen, deren Felder aufgelistet werden dürfen |
| Asset-Attributwerte lesend freigeben | Assets: Felder, die gelesen werden dürfen |
| Asset-Identifikatoren freigeben | Assets: Felder zum Wiederfinden |
| Auswahlkataloge lesend freigeben | Assets: Auswahllisten, die gelesen werden dürfen |
| Assetklassen und Feldpfade | Assets: Felder, die geändert werden dürfen |
| Auswahlwerte schreibend freigeben | Assets: Auswahlwerte, die eingetragen werden dürfen |
| Kontakte in Assets schreibend freigeben | Assets: Kontakte, die eingetragen werden dürfen |
| Verweise auf andere Assets schreibend freigeben | Assets: Verweise, die eingetragen werden dürfen |
