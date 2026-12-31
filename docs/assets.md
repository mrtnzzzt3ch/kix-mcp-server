# Assets lesen und suchen

| Werkzeug | Liefert |
| --- | --- |
| `kix_search_assets` | Treffer nach Name, Nummer, Klasse oder Status |
| `kix_list_assets` | eine Seite aller sichtbaren Assets |
| `kix_get_asset` | Nummer, Name, Klasse, Status und Zeiten |
| `kix_get_asset_attributes` | freigegebene Felder, z. B. Hersteller |
| `kix_list_asset_classes` | Klassen mit IDs |
| `kix_list_asset_deployment_states`, `kix_list_asset_incident_states` | Einsatz- und Vorfallsstatus mit IDs |
| `kix_get_asset_schema` | Felder einer Klasse |
| `kix_list_asset_field_choices` | erlaubte Auswahlwerte eines Felds |
| `kix_identify_asset`, `kix_identify_asset_by_number` | ein bestimmtes Asset sicher finden |

Suchen und Auflisten geht sofort:

```text
Suche in KIX Assets, deren Name „vm-“ enthält.
```

Höchstens 100 je Seite. `count` ist die Anzahl auf der Seite, nicht der Gesamtbestand.

## Mehr Felder lesen

Seriennummern, Standorte oder Lizenzdaten können vertraulich sein. Deshalb gibst du im
[Paketdialog](settings.md#mehr-von-assets-lesen) ausdrücklich frei, was Claude sehen darf. Nach jeder
Änderung Claude mit ⌘Q neu starten.

| Stufe | Dialogfeld | Danach möglich |
| --- | --- | --- |
| 1 | Assets: Klassen und Status auflisten | Klassen und Status mit IDs |
| 2 | Assets: Klassen, deren Felder aufgelistet werden dürfen: `[4]` | Felder der Klasse 4 |
| 3 | Assets: Felder, die gelesen werden dürfen | Inhalte der genannten Felder |

## Felder einer Klasse ansehen

```text
Zeig mir das Schema der Assetklasse 4: Feldpfade, Pflichtfelder, Typen und Auswahlkataloge.
```

Die **Feldpfade** aus der Antwort, z. B. `SectionGeneral.Vendor`, trägst du in die anderen Dialogfelder
ein.

**`supported: false` heißt: hier nicht lesbar.** Kontakte, Verweise auf andere Assets und Gruppen stehen immer
auf `false`. Schreiben lassen sie sich trotzdem, mit
[eigener Freigabe](asset-writes.md#auswahlwerte-kontakte-und-verweise).

## Inhalte lesen

Beispiel für **Assets: Felder, die gelesen werden dürfen**. Klassen-ID, dann Feldpfade:

```json
{"4":["SectionGeneral.Vendor","SectionGeneral.Model","SectionHardware.SerialNumber"]}
```

Lesbar sind einfache Text- und Datumsfelder sowie einzelne Auswahlwerte. **Nicht lesbar** sind Verweise
auf andere Assets und Gruppen wie Netzwerkanschlüsse. Den Standort eines Geräts siehst du trotzdem über
seine [Verknüpfungen](links.md).

**Auswahlwerte** speichert KIX als Zahl. Damit du die Namen siehst, trag den Katalog aus dem Schema
zusätzlich unter **Assets: Auswahllisten, die gelesen werden dürfen** ein:

```json
{"92":{"SectionGeneral.Criticality":"ITSM::ConfigItem::Service::Criticality"}}
```

**Kontakte** in Assets lassen sich nur ohne Desktop-Paket lesen, und nur in Feldern für einen einzelnen
Kontakt. Dafür `KIX_ASSET_CONTACT_FIELDS={"4":["FELDPFAD"]}` in die
[Lesekonfiguration](native-installation.md#2-zugangsdaten-ablegen) eintragen. Du bekommst die Kontakt-ID,
den Namen liefert dann `kix_get_contact`.

## Ein bestimmtes Asset sicher finden

Vor einer Änderung solltest du wissen, dass du das richtige Asset hast.

- **Du kennst die Assetnummer:** `kix_identify_asset_by_number`. Nicht mit der internen ID verwechseln.
- **Du kennst z. B. die Seriennummer:** `kix_identify_asset` vergleicht bis zu drei Merkmale exakt.

Beides verlangt, dass die Klasse unter **Assets: Felder zum Wiederfinden** mit mindestens einem Feldpfad
steht. Für Merkmale wie die Seriennummer muss genau dieses Feld dort **und** unter
**Assets: Felder, die gelesen werden dürfen** stehen, und das Schema muss es als `Searchable` ausweisen.

| Ergebnis | Bedeutung |
| --- | --- |
| `one_visible_candidate` | genau ein sichtbares Asset passt |
| `multiple_visible_candidates` | mehrere passen, du musst entscheiden |
| `split_matches` | die Merkmale passen zu **verschiedenen** Assets, also stimmt etwas nicht |
| `no_visible_candidate` | nichts Sichtbares passt vollständig |
| `incomplete` | konnte nicht zu Ende geprüft werden |

„Sichtbar“ meint: für das Lesekonto. Groß- und Kleinschreibung oder Schreibweisen von MAC-Adressen werden
nicht angeglichen.

[Assets anlegen und ändern](asset-writes.md) · [Verknüpfungen](links.md)
