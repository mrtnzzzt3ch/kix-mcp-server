# Verknüpfungen

Eine Verknüpfung verbindet ein Ticket mit einem Asset oder zwei Assets miteinander.

## Lesen

| Werkzeug | Frage |
| --- | --- |
| `kix_list_ticket_asset_links` | Welche Assets hängen an diesem Ticket? |
| `kix_list_asset_ticket_links` | Welche Tickets gibt es zu diesem Asset? |
| `kix_list_asset_relations` | Womit ist dieses Asset verbunden? |

```text
Zeig mir alle Verknüpfungen von Asset-ID 109 und erkläre, was davon abhängt.
```

- Höchstens 20 je Seite, `count` zählt Verknüpfungen, nicht Objekte.
- `outgoing` heißt: Das gefragte Objekt ist die Quelle. `incoming`: Es ist das Ziel.
- `unavailable` heißt: Das Lesekonto darf das Gegenstück nicht sehen, oder es fehlt.
- Es wird nur eine Ebene gelesen. Für ganze Ketten fragt Claude mehrmals.

Bei der Suche kann KIX intern einen fehlenden Objektnamen ergänzen. Tickets und Assets ändert das nicht.

## Anlegen und entfernen

Vorher: [Schreiben einrichten](write-setup.md). Jede Änderung braucht deine
[Freigabe](approval.md).

| Aufgabe | Vorbereiten | Ausführen |
| --- | --- | --- |
| Anlegen | `kix_prepare_link` | `kix_create_link` |
| Entfernen | `kix_prepare_link_removal` | `kix_remove_link` |

Im Paketdialog die beiden Schalter und **Erlaubte Verknüpfungstypen**, zum Beispiel:

```text
ConfigItem-ConfigItem:DependsOn; Ticket-ConfigItem:Normal
```

Vor dem Doppelpunkt stehen Quelle und Ziel, dahinter der Typ genau wie in KIX. Mehrere Typen mit Komma
trennen. `ConfigItem` ist der technische Name für Asset.

```text
Bereite eine Verknüpfung vor: vm-wiki hängt ab von host1, Typ DependsOn.
```

**Die Richtung zählt.** Bei `DependsOn` ist die Quelle das, was etwas braucht; das Ziel ist, was
gebraucht wird.

- Die Vorschau zeigt unter `existing`, womit beide schon verbunden sind. So fällt auf, wenn eine VM einen
  zweiten Host bekäme. Bei `existing_complete: false` gibt es mehr.
- Dieselbe Verknüpfung ein zweites Mal wird abgelehnt, auch in Gegenrichtung.
- Manche Verknüpfungen [legt KIX selbst an](asset-writes.md#auswahlwerte-kontakte-und-verweise).

## Was erprobt ist

Auf einem Testsystem belegt: Asset–Asset anlegen mit dem Desktop-Paket; Ticket–Asset anlegen und entfernen
unter Linux. Entfernen mit dem Desktop-Paket ist noch nicht live geprüft.
