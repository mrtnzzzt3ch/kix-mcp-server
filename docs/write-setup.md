# Schreiben einrichten

Damit darf Claude Änderungen **vorbereiten**. Ausgeführt wird nur, was du einzeln
[freigibst](approval.md). Diese Seite gilt für das Desktop-Paket;
[ohne Paket geht es hier weiter](native-installation.md#schreiben-ohne-desktop-paket).

**Beginne mit einem Testsystem** und mit nur einer Funktion.

## 1. Voraussetzungen

- Lesen funktioniert ([Installation](installation.md)).
- In KIX gibt es ein [Schreibkonto mit beiden Rollen](kix-account-setup.md#4-rolle-mcp-schreiben-anlegen).

## 2. IDs herausfinden

Du legst fest, in welchem Rahmen geschrieben werden darf. Dafür brauchst du Zahlen aus deinem KIX.
Frag Claude:

```text
Liste mir aus KIX alle Queues, Status, Prioritäten und Tickettypen mit ihren IDs auf.
```

Für Assets zuerst im Paketdialog **Assets: Klassen und Status auflisten** einschalten, Claude neu starten und
fragen:

```text
Liste mir die Assetklassen sowie die Einsatz- und Vorfallsstatus aus KIX mit ihren IDs auf.
```

Zwei Zahlen für Tickets zeigt die KIX-Oberfläche nicht an. Im Auslieferungsstand von KIX sind es:

| Feld | Eintragen |
| --- | --- |
| Notizkanal-ID | `1` (Kanal „note“) |
| Agent-Absendertyp-ID | `1` (Absendertyp „agent“) |

Wurde KIX an dieser Stelle verändert, kann ein Administrator die Werte über die KIX-Schnittstelle
nachsehen: `GET /system/communication/channels` und `GET /system/communication/sendertypes`.

## 3. Dialog ausfüllen

In Claude **Einstellungen → Desktop-App → Erweiterungen → KIX** öffnen.

**Immer:**

| Feld | Eintragen |
| --- | --- |
| Änderungen aktivieren (optional) | an |
| Kurzname der Schreibverbindung | `writer` stehen lassen |
| KIX-Schreibkonto | z. B. `example-writer` |
| Passwort des Schreibkontos | nur hier eingeben |

**Dazu je nach Funktion:**

| Du möchtest | Schalter | Außerdem ausfüllen | Name in der Prüfung |
| --- | --- | --- | --- |
| Tickets anlegen | Ticketanlage erlauben | die sechs Ticketfelder unten | `create_ticket` |
| Notizen schreiben | Interne Notizen erlauben | die sechs Ticketfelder unten | `add_note` |
| Status ändern | Statusänderungen erlauben | die sechs Ticketfelder und **Erlaubte Zielstatus-IDs** | `set_state` |
| Priorität, Queue, Typ, Zuständige ändern | Ticketfelder ändern erlauben | die sechs Ticketfelder und mindestens eine Liste **Erlaubte Ziel-…** | `set_fields` |
| Assets anlegen | Assetanlage erlauben | die drei Assetfelder unten | `create_asset` |
| Assets ändern | Assetänderungen erlauben | die drei Assetfelder unten | `update_asset` |
| Verknüpfen | Verknüpfungen anlegen erlauben | **Erlaubte Verknüpfungstypen** | `create_link` |
| Verknüpfungen lösen | Verknüpfungen entfernen erlauben | **Erlaubte Verknüpfungstypen** | `remove_link` |

**Die sechs Ticketfelder.** Sie werden für jede Ticketfunktion gebraucht, auch wenn du nur Notizen
schreiben willst. Mehrere IDs mit Komma trennen:

| Feld | Beispiel | Bedeutung |
| --- | --- | --- |
| Notizkanal-ID | `1` | siehe oben |
| Agent-Absendertyp-ID | `1` | siehe oben |
| Erlaubte Queue-IDs | `1,2` | nur Tickets in diesen Queues |
| Erlaubte Ausgangsstatus-IDs | `1,2` | nur Tickets, die jetzt diesen Status haben |
| Erlaubte Prioritäts-IDs | `2,3,4` | nur Tickets mit diesen Prioritäten |
| Erlaubte Tickettyp-IDs | `1,2` | nur Tickets dieser Typen |

**Die drei Assetfelder:**

| Feld | Beispiel | Bedeutung |
| --- | --- | --- |
| Assets: Felder, die geändert werden dürfen | `4:SectionGeneral.Vendor,SectionGeneral.Model` | welche Felder welcher Klasse |
| Erlaubte Asset-Einsatzstatus-IDs | `16` | z. B. „Production“ |
| Erlaubte Asset-Vorfallsstatus-IDs | `1` | z. B. „Operational“ |

- **Neue Tickets:** Hier gelten dieselben Listen für das neue Ticket. Sein Anfangsstatus, z. B. `new`, muss
  also unter Ausgangsstatus stehen.
- **Vorhandene Assets:** Trag auch die Status ein, die sie schon haben. Sonst lassen sie sich nicht ändern.
- **Ein falscher Feldpfad sperrt die ganze Klasse**, und `kix_writer_info` meldet das nicht. Lass Claude
  deshalb mit `kix_validate_asset` prüfen.

Die Zahlen sind Beispiele. Trage deine eigenen ein. Wie du die Feldpfade findest, steht unter
[Assets lesen](assets.md#felder-einer-klasse-ansehen). Auswahlwerte, Kontakte und Verweise brauchen
[eine weitere Freigabe](asset-writes.md#auswahlwerte-kontakte-und-verweise).

Verknüpfungstypen so eintragen: `ConfigItem-ConfigItem:DependsOn; Ticket-ConfigItem:Normal`.

## 4. Neu starten und prüfen

Speichern, Claude mit **⌘Q** beenden, neu öffnen. Dann im Chat:

```text
Ruf kix_writer_info auf.
```

| In der Antwort | Soll |
| --- | --- |
| `enabled_operations` | nennt die Funktionen, die du eingeschaltet hast |
| `configuration_errors` | leer |
| `helper_path` | Pfad zum Freigabehelfer; leer, solange keine Funktion gültig eingerichtet ist |

Das prüft nur deine Eingaben, noch nicht die Rechte in KIX.

## 5. Ausprobieren

Öffne jetzt einmal den [Freigabehelfer](approval.md#den-helfer-öffnen), damit du ihn später nicht suchen
musst. Ab der Vorbereitung läuft eine Frist von 15 Minuten.

Dann ein Testticket heraussuchen. Du brauchst seine interne ID, nicht die sichtbare Nummer:

```text
Such in KIX das Ticket mit der Nummer 2026123100001 und nenn mir Ticket-ID sowie die IDs von Queue, Status,
Priorität und Typ.
```

Alle vier Werte müssen in deinen Listen aus Schritt 3 stehen. Jetzt die Notiz, mit deiner Ticket-ID:

```text
Bereite in KIX eine interne Notiz für Ticket-ID 42 vor: Betreff „Test“, Text „Schreibtest“.
```

Claude antwortet mit einer Vorschau. In KIX ist noch nichts passiert.

**Weiter:** [Vorschlag prüfen und freigeben](approval.md)

## Wenn etwas gesperrt ist

| Beobachtung | Was tun |
| --- | --- |
| Eine Funktion fehlt in `enabled_operations` | meist fehlt ein Feld; die Meldung sagt nicht immer welches, vergleiche mit Schritt 3 |
| Gar keine KIX-Werkzeuge mehr da | [CMDB-Profil](settings.md#regeln-aus-einer-datei) und **Kurzname der Leseverbindung** prüfen |
| Alle Schreibfunktionen gesperrt | Schreibkonto oder Passwort fehlt, oder Profildatei und Dialogfelder sind gemischt |
| Änderung im Dialog wirkt nicht | Claude mit ⌘Q ganz beenden; Fenster schließen genügt nicht |
| Alter Vorschlag wird nach einer Änderung abgelehnt | Richtig so: neu vorbereiten, neu freigeben |
| „denied“ bei der Vorbereitung | [Rechte des Schreibkontos](kix-account-setup.md#wenn-etwas-nicht-geht) prüfen |

Eine fehlerhafte Schreibangabe sperrt nur Schreibfunktionen, Lesen geht weiter. Ausnahme: ein fehlerhaftes
CMDB-Profil.

## Wieder ausschalten

**Änderungen aktivieren** ausschalten, speichern, ⌘Q, neu öffnen.
