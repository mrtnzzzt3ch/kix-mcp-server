# Assets anlegen und ändern

Vorher: [Schreiben einrichten](write-setup.md). Jede Änderung braucht deine
[Freigabe](approval.md). Einen ganzen Bestand übernimmst du mit
[dieser Schritt-für-Schritt-Anleitung](inventory-transfer.md).

**Angelegte Assets kann der Server nicht löschen.** Übe in einem Testsystem.

| Aufgabe | Prüfen ohne Speichern | Vorbereiten | Ausführen |
| --- | --- | --- | --- |
| Anlegen | `kix_validate_asset` | `kix_prepare_asset` | `kix_create_asset` |
| Ändern | `kix_validate_asset_update` | `kix_prepare_asset_update` | `kix_update_asset` |

```text
Prüfe zuerst, ob es das Asset schon gibt. Bereite dann in KIX einen Computer „vm-wiki“ vor: Hersteller
Beispiel GmbH, Erstnutzung 15.01.2026, Einsatzstatus Production, Vorfallsstatus Operational.
```

## So verhält es sich

- **Pflichtfelder** nennt die Prüfung. Unbekanntes lieber offenlassen als raten.
- **Beim Ändern bleibt alles andere erhalten.** Kann der Server einen vorhandenen Inhalt nicht sicher
  übernehmen, lehnt er die Änderung ab, statt etwas zu verlieren.
- **Listen werden ganz ersetzt.** Willst du einen Eintrag ergänzen, müssen die alten mit in die Liste.
- **Nicht änderbar** sind Klasse und Assetnummer. Die Nummer vergibt KIX.
- Höchstens 20 Attribute je Vorschlag, 10 Klassen, 20 freigegebene Feldpfade je Klasse.
- **Ein falscher Feldpfad in der Freigabe sperrt die ganze Klasse.** Die Prüfung meldet dann `policy_blocked`.

## Welche Felder gehen

| Feldart | So sieht der Wert aus |
| --- | --- |
| Text | `"Beispiel GmbH"` |
| Datum | `"2026-01-15"` |
| Datum und Zeit | `"2026-01-15 08:00:00"`, KIX-Serverzeit |
| Auswahlwert | `{"catalog_item_id": 71}` |
| Kontakt | `{"contact_id": 42}` oder `{"contact_ids": [42, 43]}` |
| Verweis auf ein Asset | `{"asset_id": 51}` oder `{"asset_ids": [70, 71]}` |
| Gruppe mit Unterfeldern | [siehe unten](#gruppen-mit-unterfeldern) |

Ob ein Feld einen oder mehrere Werte fasst, steht im [Schema](assets.md#felder-einer-klasse-ansehen).
Nicht möglich: Anhänge, Organisationen, SLA-Verweise, verschachtelte Gruppen, mehrere Auswahlwerte in
einem Feld.

## Auswahlwerte, Kontakte und Verweise

Diese Felder verlangen im Paketdialog **zwei** Einträge: den Pfad unter **Assets: Felder, die geändert werden dürfen**
und zusätzlich, welche Werte erlaubt sind.

**Assets: Auswahlwerte, die eingetragen werden dürfen:** Katalog und erlaubte Werte

```json
{"92":{"SectionGeneral.Criticality":{"catalog_class":"ITSM::ConfigItem::Service::Criticality","item_ids":[71,72]}}}
```

Die IDs liefert `kix_list_asset_field_choices`; dafür muss der Katalog
[lesend freigegeben](assets.md#inhalte-lesen) sein.

**Assets: Kontakte, die eingetragen werden dürfen:** erlaubte Kontakt-IDs

```json
{"4":{"SectionGeneral.AssignedContact":{"contact_ids":[42,43]}}}
```

**Assets: Verweise, die eingetragen werden dürfen:** erlaubte **Klassen** der Ziele

```json
{"4":{"SectionGeneral.Location":{"class_ids":[7,8]}}}
```

**Auch vorhandene Werte müssen freigegeben sein.** Beim Ändern prüft der Server jeden Auswahlwert, Kontakt und
Verweis, der schon im Asset steht. Fehlt einer in der Freigabe oder ist er ungültig, wird die Änderung
abgelehnt, auch wenn du dieses Feld gar nicht anfassen willst.

> **KIX legt zu manchen Verweisen selbst eine Verknüpfung an**, zum Beispiel vom Raum zum Computer. Die
> Vorschau zeigt das unter `automatic_link`. Lege sie nicht zusätzlich an. Änderst du den Verweis, löscht
> KIX Verknüpfungen dieses Typs zum alten Ziel, auch von Hand angelegte.

## Gruppen mit Unterfeldern

Zum Beispiel ein Netzwerkanschluss mit IP-Adresse. Jede Zeile bekommt eine Nummer (`#1` bis `#9`). Die
Gruppe selbst und jedes Unterfeld werden einzeln freigegeben:

```text
SectionNetwork.NIC#1
SectionNetwork.NIC#1.IPoverDHCP
SectionNetwork.NIC#1.IPAddress
SectionNetwork.NIC#1.Network
```

- Eine benutzte Zeile braucht den Wert der Gruppe (hier den Namen des Anschlusses) und alle
  Pflicht-Unterfelder.
- Zeilen ohne Lücke füllen: erst `#1`, dann `#2`.
- Hat ein Asset mehr Zeilen, als du freigegeben hast, wird die Änderung abgelehnt.
- Für `kix_list_asset_field_choices` die Nummer weglassen: `SectionNetwork.NIC.IPoverDHCP`.

## Keine Geheimnisse

Lizenzschlüssel und Passwörter gehören nicht in freigegebene Felder. Der Server erkennt sie nicht
automatisch.

## Was erprobt ist

Auf einem Testsystem belegt: Anlegen und Ändern in mehreren Klassen, Auswahlwerte, Verweise, Kontakte und
Gruppen. Kontakte wurden nicht über das Desktop-Paket geprüft.
