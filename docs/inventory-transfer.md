# IT-Bestand in KIX übernehmen: Schritt für Schritt

Du hast eine Liste deiner Geräte, VMs, Dienste und Programme und möchtest sie als Assets in KIX
haben, samt Verknüpfungen. Diese Anleitung führt dich mit einem erfundenen Beispiel durch den
ganzen Weg. Claude liest, prüft und bereitet vor. Du gibst jeden Vorschlag selbst frei.

**Zuerst in einem Testsystem arbeiten.** Angelegte Assets lassen sich mit diesem Server nicht
löschen.

## Auf einen Blick

| Schritt | Wer | Was |
| --- | --- | --- |
| [1. Vorbereiten](#1-vorbereiten) | du | Paket, zwei KIX-Konten, Rechte |
| [2. Felder ansehen](#2-felder-in-deinem-kix-ansehen) | Claude | Klassen, Pflichtfelder und IDs lesen |
| [3. Schreiben einrichten](#3-schreiben-einrichten) | du | Dialog ausfüllen, Claude neu starten |
| [4. Liste festlegen](#4-liste-festlegen) | beide | Bestand prüfen, Lücken klären |
| [5. In Runden übernehmen](#5-in-runden-übernehmen) | beide | vorbereiten, freigeben, ausführen, zurücklesen |
| [6. Abnehmen](#6-abnehmen) | du | Übersicht aus KIX mit der Wirklichkeit vergleichen |

## 1. Vorbereiten

1. [Paket installieren](package-dialog.md) und das Lesekonto eintragen, Version ab 0.41.
2. [Zwei Konten in KIX einrichten](kix-account-setup.md): eins zum Lesen, eins zum Schreiben.
   Räume die Rollen auf, **bevor** du beginnst.
3. Dem **Schreibkonto** die Rechte für die Übernahme geben:

| Typ | Ziel | Rechte | Wofür |
| --- | --- | --- | --- |
| Base::Asset | jede benutzte Klasse | CREATE, READ, UPDATE | anlegen und ändern |
| Ressource | `/cmdb/configitems` samt Versionen der Assets | READ, CREATE | anlegen und ändern |
| Ressource | `/system/cmdb`, `/system/cmdb/classes`, `/system/generalcatalog` | READ | Felder und Auswahlwerte prüfen |
| Ressource | `/links` | READ, CREATE | verknüpfen |

Das **Lesekonto** braucht READ auf dieselben Bereiche. Die Tabelle ist ein Ausgangspunkt, kein
geprüftes Minimalprofil: Übergeordnete Ressourcen und vorhandene Rollen wirken mit
([Einzelheiten](kix-account-setup.md#leserechte-nach-funktionsumfang)).

> Fehlt CREATE für eine Klasse, gelingt die Vorbereitung trotzdem. Erst das Anlegen wird abgelehnt
> und sperrt danach weitere Anlagen dieser Klasse. Prüfe die Rechte deshalb vorher für **jede**
> Klasse.

## 2. Felder in deinem KIX ansehen

Klassen-IDs, Felder und Auswahlwerte unterscheiden sich je System. Trage im Paketdialog zunächst
nur die Leserfelder ein:

| Feld | Eintragen |
| --- | --- |
| CMDB-Kataloge lesend erkunden | an |
| Klassenschemata lesend freigeben | `[4,5,6,7,8,9,10,92]` (deine Klassen-IDs) |
| Auswahlkataloge lesend freigeben | siehe unten |

```json
{"4":{"SectionNetwork.NIC.IPoverDHCP":"ITSM::ConfigItem::YesNo"},"5":{"SectionNetwork.NIC.IPoverDHCP":"ITSM::ConfigItem::YesNo"},"92":{"SectionGeneral.Criticality":"ITSM::ConfigItem::Service::Criticality"}}
```

Speichern, Claude Desktop mit ⌘Q beenden und neu starten. Kennst du deine Klassen-IDs noch nicht,
schalte zuerst nur die Kataloge ein, lass dir die Klassen zeigen und ergänze danach den Rest.

Dann im Chat:

```text
Zeig mir die Assetklassen und Status in KIX. Lies für Location, Building, Room, Network, Software,
Computer, Hardware und Service die Felder und nenne mir Pflichtfelder, Verweise, Auswahlwerte und
IDs. Nur lesen, nichts vorbereiten.
```

So sieht es im geprüften KIX 18.38 aus. **Deine IDs können anders sein.**

| Klasse | ID | Pflichtfeld | Verweise |
| --- | --- | --- | --- |
| Location (Standort) | 6 | – | – |
| Building (Gebäude) | 7 | – | Standort |
| Room (Raum) | 8 | – | Gebäude |
| Network (Netz) | 9 | – | – |
| Software (Programm) | 10 | – | – |
| Computer | 4 | Datum der Erstnutzung | Ort, Netz, Programme |
| Hardware | 5 | Datum der Erstnutzung | Ort, Netz |
| Service (Dienst) | 92 | Kritikalität | ein Gerät, ein anderer Dienst |

Wer einen Netzwerkanschluss einträgt, muss dazu auch „IP over DHCP“ angeben.

## 3. Schreiben einrichten

Im Paketdialog das Schreibkonto samt Passwort eintragen. Diese Schalter einschalten: **Änderungen
aktivieren**, **Assetanlage erlauben**, **Assetänderungen erlauben**, **Verknüpfungen anlegen
erlauben**. Dann:

| Feld | Eintragen |
| --- | --- |
| Erlaubte Asset-Einsatzstatus-IDs | `16` (im Beispiel „Production“) |
| Erlaubte Asset-Vorfallsstatus-IDs | `1` (im Beispiel „Operational“) |
| Erlaubte Verknüpfungstypen | `ConfigItem-ConfigItem:DependsOn` |
| Assetklassen und Feldpfade | Block A |
| Auswahlwerte schreibend freigeben | Block B, mit deinen IDs |
| Verweise auf andere Assets schreibend freigeben | Block C |

**Block A**, eine Zeile ohne Umbruch:

```text
6:SectionGeneral.Note;7:SectionGeneral.ParentLocation,SectionGeneral.Note;8:SectionGeneral.ParentLocation,SectionGeneral.Floor,SectionGeneral.Note;9:NetworkAddress#1,NetworkAddress#1.SubnetMask,NetworkAddress#1.Gateway;10:SectionGeneral.Product#1,SectionGeneral.Product#1.Version,SectionGeneral.Vendor,Note;4:SectionGeneral.Vendor,SectionGeneral.Model,SectionGeneral.Description,SectionGeneral.Note,SectionGeneral.Location,SectionNetwork.FQDN,SectionNetwork.NIC#1,SectionNetwork.NIC#1.IPoverDHCP,SectionNetwork.NIC#1.IPAddress,SectionNetwork.NIC#1.Network,SectionSoftware.OperatingSystem,SectionSoftware.InstalledSoftware,SectionWarranty.FirstUsageDate;5:SectionGeneral.Vendor,SectionGeneral.Model,SectionGeneral.Description,SectionGeneral.Note,SectionGeneral.Location,SectionNetwork.NIC#1,SectionNetwork.NIC#1.IPoverDHCP,SectionNetwork.NIC#1.IPAddress,SectionNetwork.NIC#1.Network,SectionWarranty.FirstUsageDate;92:SectionGeneral.Criticality,SectionGeneral.Specification,SectionDependencies.RequiredAsset
```

**Block B** (61/62 für Ja/Nein und 71/72 für die Kritikalität sind erfunden):

```json
{"4":{"SectionNetwork.NIC#1.IPoverDHCP":{"catalog_class":"ITSM::ConfigItem::YesNo","item_ids":[61,62]}},"5":{"SectionNetwork.NIC#1.IPoverDHCP":{"catalog_class":"ITSM::ConfigItem::YesNo","item_ids":[61,62]}},"92":{"SectionGeneral.Criticality":{"catalog_class":"ITSM::ConfigItem::Service::Criticality","item_ids":[71,72]}}}
```

**Block C** (welches Feld auf welche Klassen zeigen darf):

```json
{"7":{"SectionGeneral.ParentLocation":{"class_ids":[6]}},"8":{"SectionGeneral.ParentLocation":{"class_ids":[7]}},"4":{"SectionGeneral.Location":{"class_ids":[7,8]},"SectionNetwork.NIC#1.Network":{"class_ids":[9]},"SectionSoftware.InstalledSoftware":{"class_ids":[10]}},"5":{"SectionGeneral.Location":{"class_ids":[7,8]},"SectionNetwork.NIC#1.Network":{"class_ids":[9]}},"92":{"SectionDependencies.RequiredAsset":{"class_ids":[4,5]}}}
```

Nutzt du ein [Betreiberprofil als Datei](package-dialog.md#vorhandenes-betreiberprofil-weiterverwenden),
gehören diese Angaben dorthin und die Dialogfelder dieser Tabelle bleiben leer. Beides gemischt
sperrt alle Schreibfunktionen.

Speichern, **Claude Desktop mit ⌘Q beenden und neu starten**. Dann im Chat: „Ruf
`kix_writer_info` auf.“ Unter `configuration_errors` darf nichts stehen. Die Antwort nennt auch den
Pfad des Helfers, den du gleich brauchst (`helper_path`).

## 4. Liste festlegen

Schreib den Bestand auf, bevor etwas vorbereitet wird. Unser Beispiel ist die erfundene
„Beispiel GmbH“:

| Art | Name | Angaben |
| --- | --- | --- |
| Standort | Musterstadt | |
| Gebäude | Bürohaus | in Musterstadt |
| Raum | Serverraum | Bürohaus, Keller |
| Raum | Büro | Bürohaus, Erdgeschoss |
| Netz | Büronetz | 192.0.2.0, Maske 255.255.255.0, Gateway 192.0.2.1 |
| Programm | Beispiel-Wiki | Version 3.2 |
| Programm | Beispiel-Datenbank | Version 16 |
| Programm | Beispiel-Rechnung | Version unbekannt |
| Host | host1 | 192.0.2.11, Serverraum |
| Host | host2 | 192.0.2.12, Serverraum |
| VM | vm-wiki | 192.0.2.21, auf host1, Beispiel-Wiki |
| VM | vm-db | 192.0.2.22, auf host2, Beispiel-Datenbank |
| VM | vm-rechnung | 192.0.2.23, auf host2, Beispiel-Rechnung |
| Hardware | switch1 | 192.0.2.2, Serverraum |
| Hardware | drucker1 | 192.0.2.31, Büro |
| Dienst | Virtualisierung | läuft auf host1 und host2 |
| Dienst | Wiki | läuft auf vm-wiki, braucht Datenbank |
| Dienst | Datenbank | läuft auf vm-db |
| Dienst | Rechnungen | läuft auf vm-rechnung, braucht Datenbank |

Vorher klären:

- **Unbekanntes leer lassen**, nicht raten. Angenommene Werte in der Notiz als angenommen vermerken.
- **Erstnutzung ist Pflicht.** Ist das Datum unbekannt, entscheide dich für einen Ersatz,
  zum Beispiel den Tag der Bestandsaufnahme, und schreib das in die Notiz.
- **Keine Passwörter und Lizenzschlüssel** übernehmen.
- **Programme nicht doppelt führen:** Betriebssysteme stehen im Feld „Operating System“ des
  Computers, nicht zusätzlich als Programm.
- **Kritikalität selbst festlegen.** Sie sagt, wie wichtig ein Dienst für deine Arbeit ist. Das kann
  Claude nicht wissen.
- **Nach Dubletten suchen:** Claude soll vorab prüfen, was schon in KIX steht.

## 5. In Runden übernehmen

Ein Verweis braucht ein Ziel, das es in KIX schon gibt. Daraus ergibt sich die Reihenfolge:

| Runde | Inhalt | Vorschläge im Beispiel |
| --- | --- | --- |
| 1 | Standort, Netz, Programme | 5 |
| 2 | Gebäude | 1 |
| 3 | Räume | 2 |
| 4 | Computer und Hardware mit Ort, Netz und Programmen | 7 |
| 5 | VMs mit ihrem Host verknüpfen; Dienste mit ihrem Gerät anlegen | 7 |
| 6 | weitere Abhängigkeiten der Dienste | 3 |

### So läuft jede Runde ab

1. **Vorbereiten:** „Bereite Runde 1 vor und zeig mir eine Tabelle mit allem, was angelegt wird.“
2. **Freigeben:** Helfer über `helper_path` öffnen, **Enter**, dann **alle**, alles durchsehen, **ja**.
   Bei nur einem Vorschlag entfällt **alle**.
3. **Ausführen:** Im Chat sofort „Fertig“ schreiben. Claude führt die Vorschläge einzeln aus.
4. **Zurücklesen:** Claude liest die neuen Assets und Verknüpfungen aus KIX und nennt dir die IDs.
   Erst dann beginnt die nächste Runde.

> **Du hast 15 Minuten ab der Vorbereitung, und zwar für Durchsicht und Ausführung zusammen.** Der
> Helfer nimmt höchstens 25 Vorschläge auf einmal. Teile große Runden lieber in Gruppen von etwa 10.
> Läuft die Frist ab, bevor etwas ausgeführt wurde, ist nichts geschrieben: neu vorbereiten und neu
> freigeben.

### Was Claude vorbereitet

Die Asset-IDs vergibt KIX. Im Beispiel haben die früheren Runden diese ergeben: Büronetz 102,
Beispiel-Wiki 103, Serverraum 107, host1 109, vm-wiki 111.

Runde 1, Netz (`kix_prepare_asset`, Klasse 9):

```json
{"NetworkAddress#1":"192.0.2.0","NetworkAddress#1.SubnetMask":"255.255.255.0","NetworkAddress#1.Gateway":["192.0.2.1"]}
```

Runde 1, Programm (Klasse 10). Ohne bekannte Version entfällt die zweite Angabe:

```json
{"SectionGeneral.Product#1":"Beispiel-Wiki","SectionGeneral.Product#1.Version":"3.2"}
```

Runde 4, Computer (Klasse 4):

```json
{"SectionGeneral.Description":"VM für das Wiki","SectionNetwork.NIC#1":"eth0","SectionNetwork.NIC#1.IPoverDHCP":{"catalog_item_id":62},"SectionNetwork.NIC#1.IPAddress":["192.0.2.21"],"SectionNetwork.NIC#1.Network":{"asset_id":102},"SectionSoftware.InstalledSoftware":{"asset_ids":[103]},"SectionWarranty.FirstUsageDate":"2026-01-15"}
```

Hosts und Hardware bekommen zusätzlich `"SectionGeneral.Location":{"asset_id":107}`. Bei VMs
ergibt sich der Ort aus ihrem Host.

Runde 5, Dienst (Klasse 92):

```json
{"SectionGeneral.Criticality":{"catalog_item_id":71},"SectionGeneral.Specification":"Internes Wiki","SectionDependencies.RequiredAsset":{"asset_id":111}}
```

Verknüpfungen entstehen mit `kix_prepare_link`, Typ `DependsOn`. Quelle ist, was etwas braucht, Ziel
ist, was gebraucht wird:

| Runde | Quelle | Ziel |
| --- | --- | --- |
| 5 | vm-wiki | host1 |
| 5 | vm-db | host2 |
| 5 | vm-rechnung | host2 |
| 6 | Dienst Virtualisierung | host2 |
| 6 | Dienst Wiki | Dienst Datenbank |
| 6 | Dienst Rechnungen | Dienst Datenbank |

Ein Dienst fasst in seinem Feld nur **ein** Gerät. Deshalb steht host1 im Feld von
„Virtualisierung“, host2 kommt in Runde 6 als eigene Verknüpfung dazu.

### Diese Verknüpfungen legt KIX selbst an

Nicht zusätzlich von Hand anlegen. Die Vorschau nennt sie unter `automatic_link`.

| Feld | Verknüpfung |
| --- | --- |
| Ort oder Gebäude | `Includes` vom Ort zum Asset |
| Netz am Anschluss | `ConnectedTo` vom Gerät zum Netz |
| Programme am Computer | `RelevantTo` vom Computer zum Programm |
| Gerät am Dienst | `DependsOn` vom Dienst zum Gerät |

## 6. Abnehmen

Im Chat:

```text
Lies Hosts, VMs, Dienste und ihre Verknüpfungen aus KIX und stell sie als Tabelle zusammen. Nenne
VMs ohne Host, Dienste ohne Gerät und Rechner ohne Dienst. Nur lesen.
```

Für das Beispiel sollte das herauskommen:

| Host | VM | Dienst |
| --- | --- | --- |
| host1 | vm-wiki | Wiki |
| host2 | vm-db | Datenbank |
| host2 | vm-rechnung | Rechnungen |
| host1, host2 | – | Virtualisierung |

Vergleiche das mit der Wirklichkeit, nicht mit deiner Liste: Fehler in der Liste stehen jetzt auch
in KIX. Danach gilt der Bestand nur, solange du ihn pflegst. Vor allem Versionen veralten mit jedem
Update.

## Wenn etwas hakt

| Beobachtung | Was tun |
| --- | --- |
| „Asset plan expired“ | Frist abgelaufen. Wurde der Vorschlag nie ausgeführt: neu vorbereiten und neu freigeben. |
| Schreiben wird nach einer Änderung der Einstellungen abgelehnt | Claude Desktop mit ⌘Q neu starten, dann neu vorbereiten. Alte Vorschläge gelten nicht mehr. |
| Alle Schreibfunktionen gesperrt | `kix_writer_info` ansehen. Häufig sind Profildatei und Dialogfelder gemischt oder das Passwort fehlt. |
| Anlage von KIX abgelehnt | Meist fehlt CREATE für die Klasse. Weitere Anlagen der Klasse sind gesperrt, bis du den Vorgang [im Helfer abschließt](writer-package.md#wenn-eine-asset-anlage-abgelehnt-wurde). |
| Ergebnis unklar, etwa nach einem Verbindungsabbruch | **Nicht wiederholen und keine Sperrdatei löschen.** Erst in KIX nachsehen, was geschrieben wurde. |
| „A typed asset_id selection is required“ | Das Feld fasst nur ein Ziel. Weitere Ziele als eigene Verknüpfung anlegen. |
| Der Helfer zeigt beim Ändern nur eine Asset-ID | Lass dir vorher eine Tabelle mit ID und Name geben und vergleiche damit. |

## Was davon erprobt ist

Live auf einem Testsystem mit KIX 18.38 und dem Paket 0.41.0 unter macOS belegt sind alle hier
benutzten Klassen und automatischen Verknüpfungen, Verknüpfungen mit `DependsOn` und die
Sammelfreigabe ([Nachweis](integration-validation.md#bestandsübernahme-abnahme-durch-den-betreiber-31122026)).

Noch nicht live erprobt:

- der Beispielbestand selbst und genau diese Rundenfolge. Im echten Lauf kamen Ort und Programme
  erst später per Änderung an die Computer. Ein neuer Computer mit Ort, Netz und Programmen in einem
  Schritt bestand die technische Vorprüfung, wurde so aber nicht angelegt;
- gemischte Runden aus Assets und Verknüpfungen in einer Sammelfreigabe;
- die Schreibfelder direkt im Paketdialog. Der echte Lauf nutzte ein Betreiberprofil als Datei.

## Weiterlesen

[Verweise und Gruppen](asset-references-and-groups.md) ·
[Verknüpfungen](link-writes.md) ·
[Auswahlwerte](asset-catalog-selections.md) ·
[Helfer und Sammelfreigabe](writer-package.md#6-selbst-prüfen-und-freigeben)
