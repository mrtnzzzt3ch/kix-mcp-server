# Tickets anlegen und ändern

Vorher: [Schreiben einrichten](write-setup.md). Jede Änderung braucht deine
[Freigabe](approval.md).

| Aufgabe | Vorbereiten | Ausführen |
| --- | --- | --- |
| Ticket anlegen | `kix_prepare_ticket` | `kix_create_ticket` |
| Interne Notiz | `kix_prepare_ticket_note` | `kix_add_ticket_note` |
| Status ändern | `kix_prepare_ticket_state` | `kix_set_ticket_state` |
| Queue, Priorität, Typ, Besitzer, Verantwortlicher | `kix_prepare_ticket_fields` | `kix_set_ticket_fields` |

Überall gilt: Die Werte müssen in den erlaubten Listen des Paketdialogs stehen. Hat sich das Ticket
seit der Vorbereitung verändert, wird nichts geschrieben. **Benachrichtigungen und Automatiken deines KIX
können trotzdem anspringen.**

## Ticket anlegen

```text
Bereite ein Ticket vor: Titel „Drucker im Büro druckt nicht“, Queue Service Desk, Typ Incident,
Priorität normal, Status new. Text: „Papierstau, Gerät ausgeschaltet.“
```

Das Ticket bekommt genau einen internen Artikel als Klartext. Empfänger, Kunde, Besitzer und Anhänge
lassen sich dabei nicht setzen. KIX kann den Besitzer selbst zuweisen.

## Interne Notiz

```text
Bereite für Ticket-ID 42 eine interne Notiz vor: „Ersatzteil bestellt.“
```

Betreff bis 128, Text bis 2.000 Zeichen. Für Kunden unsichtbar, keine E-Mail durch die Notiz selbst.

## Status ändern

```text
Bereite vor: Ticket-ID 42 auf den Status „closed“ setzen.
```

- Der Zielstatus muss vom Typ neu, offen oder geschlossen sein. Wartestatus gehen nicht.
- Beim Schließen kann KIX das Ticket entsperren. Die Vorschau zeigt das als `may_unlock`.

## Queue, Priorität, Typ, Besitzer, Verantwortlicher

```text
Bereite vor: Ticket-ID 42 auf Priorität hoch und in die Queue Netzwerk verschieben.
```

- Mehrere Felder gehen in einem Vorschlag. Leere Ziel-Liste im Dialog heißt: Feld gesperrt.
- Nur neue und offene Tickets. Benutzer 1 wird als Ziel immer abgelehnt.
- Benutzer-IDs musst du selbst nennen, eine Benutzersuche gibt es nicht.
- KIX setzt die Felder nacheinander. Bricht es ab, kann ein Teil geändert sein; dann ist der Vorgang
  [ungeklärt](approval.md#wenn-das-ergebnis-unklar-ist).
- Queue-, Besitzer- und Verantwortlichenwechsel können Kollegen benachrichtigen (`may_notify`).
- Wähle nur Ziel-Queues, die das Schreibkonto lesen darf. Sonst kann der Server das Ergebnis nicht prüfen.

## Was erprobt ist

Auf einem Testsystem belegt: Ticket anlegen, Notiz, Status von offen auf geschlossen,
Prioritätswechsel. Noch nicht live belegt: Wechsel von Queue, Typ, Besitzer und Verantwortlichem sowie
mehrere Felder auf einmal. Ein Versuch mit dem Tickettyp blieb ungeklärt; probiere diese Felder nur an
einem Testticket.
