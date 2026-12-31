# Verweise auf andere Assets und Gruppen mit Unterfeldern

**Status: ab 0.41, synthetisch getestet. Live auf dem Testsystem belegt
(30.12.2026): einzelner Verweis samt automatischer Verknüpfung und je eine Gruppenzeile, auch mit
Auswahl- und Verweisfeld ([Nachweis](integration-validation.md#verweise-und-gruppen-in-assets-live-30122026-unveröffentlicht));
Dienste mit Verweis auf ihren Server (31.12.2026,
[Nachweis](integration-validation.md#bestandsübernahme-teil-2-dienste-live-31122026));
Standort, Gebäude, Räume und Geräte (31.12.2026,
[Nachweis](integration-validation.md#bestandsübernahme-teil-2-standorte-und-räume-live-31122026));
Software mit Produktversion und mehrwertiger Verweis vom Computer (31.12.2026,
[Nachweis](integration-validation.md#bestandsübernahme-teil-2-software-live-31122026)).**

Damit lassen sich in Assets zwei Feldarten setzen, die vorher gesperrt waren:

- **Verweise** (KIX-Feldtyp `CIClassReference`), z. B. Standort, übergeordnetes Gebäude,
  installierte Software.
- **Gruppen mit Unterfeldern**, z. B. Netzwerkanschluss mit IP-Adresse und Netz, Netzadresse mit
  Subnetzmaske und Gateway, Produkt mit Version.

Beides ist standardmäßig aus. Es gilt der normale Weg: Vorschau, Freigabe im lokalen Helfer,
Ausführung, Rückprüfung.

## Verweise freigeben

Der Pfad steht bei den Asset-Schreibfeldern und zusätzlich mit den erlaubten **Klassen der
Ziel-Assets** in der Verweisfreigabe. Paketdialog, Feld „Verweise auf andere Assets schreibend
freigeben“ (im Betreiberprofil `asset.reference_fields`, im `.env`-Betrieb
`KIX_WRITE_ASSET_REFERENCE_FIELDS`):

```json
{"4":{"SectionGeneral.Location":{"class_ids":[6,7,8]}}}
```

Die Klassen-IDs unterscheiden sich je KIX-System; `kix_list_asset_classes` zeigt sie.

Im Vorschlag wird ein Ziel über seine Asset-ID gewählt: `{"asset_id": 51}` bei einem einzelnen
Wert, `{"asset_ids": [70, 71]}` bei mehrwertigen Feldern (vollständige neue Liste, höchstens 25).
Vor dem Plan und erneut vor dem Schreiben liest der Server jedes Ziel und lehnt ab, wenn es nicht
lesbar ist, seine Klasse nicht freigegeben ist oder nicht zur Klassendefinition passt. KIX selbst
prüft das nicht. Auch bereits gespeicherte Verweise werden mitgeprüft. Die Vorschau nennt unter
`reference_changes` Klasse, Nummer und Name der Ziele.

> **KIX legt eigene Verknüpfungen an.** Zu jedem Verweisfeld kann die Klassendefinition einen
> Verknüpfungstyp nennen. KIX erzeugt dann beim Speichern selbst eine Verknüpfung zum Ziel. Ändert
> sich der Verweis, löscht KIX Verknüpfungen dieses Typs zum alten Ziel, auch von Hand angelegte.
> Die Vorschau zeigt Typ und Richtung unter `automatic_link`.

> **Rechte in KIX:** Das Schreibkonto braucht `Base::Asset` mit CREATE, READ und UPDATE für jede
> Klasse, in der es Assets anlegt, und READ für die Klassen der Ziele. Fehlt CREATE für eine Klasse,
> gelingt der Vorschlag trotzdem und erst das Anlegen wird abgelehnt.

## Gruppen freigeben

Eine Gruppe wird zeilenweise freigegeben. `#1` ist die erste Zeile, möglich sind 1 bis 9. Der Wert
der Gruppe selbst und jedes Unterfeld bekommen einen eigenen Pfad:

```text
SectionNetwork.NIC#1
SectionNetwork.NIC#1.IPoverDHCP
SectionNetwork.NIC#1.IPAddress
SectionNetwork.NIC#1.Network
```

- Auswahl- und Verweisfelder einer Zeile brauchen ihre übliche Freigabe unter demselben Pfad.
- Eine benutzte Zeile braucht den Wert der Gruppe selbst und alle Pflicht-Unterfelder.
- Zeilen werden ohne Lücken gefüllt; geleert werden kann nur von hinten.
- Hat ein Asset mehr Zeilen, als freigegeben sind, wird eine Änderung abgelehnt statt Daten zu
  verlieren.
- Je Klasse sind höchstens 20 Pfade möglich, je Vorschlag höchstens 20 Attribute.
- `kix_list_asset_field_choices` nimmt den Pfad ohne Zeilennummer
  (`SectionNetwork.NIC.IPoverDHCP`).
- Lizenzschlüssel und andere Geheimnisse gehören nicht in diese Freigabe.

## Grenzen

Lesen über `kix_get_asset_attributes`, Identifikation und CMDB-Abgleich bleiben bei einfachen
Feldern. Nicht mit einem [CMDB-Profil](cmdb-profile.md) kombinierbar. Verschachtelte Gruppen,
Anhänge, Organisationen und SLA-Verweise bleiben gesperrt.

Belege: [API-Analyse](kix-api-analysis.md#verweisfelder-und-gruppen-in-assets).
