# Ticketfelder ändern (Roadmap Schritt 3)

Entwurf vom 19.12.2026, Betreiberentscheidungen vom 23.12.2026 eingearbeitet. **Umgesetzt am
24.12.2026 gegen Mocks** (siehe „Umsetzung“ unten), nicht live geprüft. Belege aus
kix-backend `b048c26` (Quelltext gelesen, nicht live verifiziert). Nach der Regel „Keine
Arbeit umsonst“ (AGENTS.md) wird vor dem Bauen das Testsystem angesehen (Schritt 0 unten).

## Ziel

Queue, Priorität, Typ, Besitzer (Owner) und Verantwortlicher (Responsible) eines
vorhandenen Tickets über das bestehende Muster ändern: Vorschau → lokale Freigabe →
Ausführung → Rückprüfung, 15-Minuten-TTL, Pending vor dem Request, keine automatischen
Wiederholungen. Vorbild ist die Statusänderung (0.9), die dieselbe Route nutzt.

## Belege aus dem Backend

- [TicketPatchRequest](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketPatchRequest.json):
  `PATCH /tickets/{TicketID}` mit `Ticket.QueueID`, `PriorityID`, `TypeID`, `OwnerID`,
  `ResponsibleID` (Ganzzahlen). Name-Varianten (`Queue`, `Owner` …) werden nicht gesendet.
- [TicketUpdate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/TicketUpdate.pm):
  - `_CheckTicket` prüft nur Titel, Artikel, dynamische Felder und PendingTime – **keine**
    Gültigkeit von Queue, Typ, Priorität oder Benutzer. Die Prüfung der Ziel-IDs liegt also
    beim Client (wie bei D2b).
  - Ohne `StateID` im Request setzt das Backend intern die aktuelle `StateID` ein. Dadurch
    gilt die Statuslogik auch für reine Feldänderungen: Ist das Ticket in einem
    `close*`-Status, wird es **entsperrt**; ist es `pending*` ohne gespeicherte PendingTime,
    schlägt das Update fehl.
  - Felder werden **nacheinander** gesetzt (Titel, Queue, Typ, Status, Kontakt, Priorität,
    Owner, Responsible, Lock). Ein Fehler mittendrin hinterlässt Teiländerungen; jede
    Änderung ist ein eigener Historieneintrag.
  - Gleicher Wert wie vorher → kein Aufruf für dieses Feld.
- [Ticket.pm](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/Ticket.pm):
  - `TicketQueueSet` löst `NotificationMove` aus (nicht bei geschlossenen Tickets),
    `TicketOwnerSet` `NotificationOwnerUpdate`, `TicketResponsibleSet`
    `NotificationResponsibleUpdate`. Über die API lässt sich das nicht unterdrücken
    (`SendNoNotification` ist kein API-Feld). **Benachrichtigungen an Agenten sind möglich.**
  - `TicketPrioritySet`/`TicketTypeSet` lösen nur Update-Events aus (Automationen/Jobs der
    Installation können darauf reagieren).
  - Owner/Responsible: nur `UserLookup` (Benutzer existiert); weder Gültigkeit noch
    Agentenkontext noch Queue-Recht werden geprüft. Owner 1 erzwingt Entsperren.
- Lesbare Stammdaten: `GET /system/ticket/queues/{id}`, `/system/ticket/priorities/{id}`,
  `/system/ticket/types/{id}`, `/system/users/{id}` (Einzel-GET, ID/Name/ValidID).

## Vorschlag Umfang

- Neue Operation `set_fields` mit Werkzeugen `kix_prepare_ticket_fields` /
  `kix_set_ticket_fields`, eigener Schalter `KIX_WRITE_TICKET_FIELDS_ENABLED` (Standard aus)
  und je Feld eine Allowlist von Ziel-IDs (`KIX_WRITE_ALLOWED_QUEUE_IDS`, `…_PRIORITY_IDS`,
  `…_TYPE_IDS`, `…_OWNER_IDS`, `…_RESPONSIBLE_IDS`, Standard leer = Feld gesperrt).
- Vorschau: Ticket frisch lesen (wie Statusänderung), jedes Ziel per Einzel-GET prüfen
  (existiert, ValidID 1; Benutzer zusätzlich gültig), vorher/nachher mit Namen anzeigen,
  ausdrücklicher Hinweis auf mögliche Benachrichtigungen (Queue/Owner/Responsible).
  Tickets in einem `close*`-Status werden schon in der Vorschau abgelehnt (Entscheidung 3).
- Ausführung: erneute Prüfung unter Plansperre, genau ein PATCH nur mit den geänderten
  Feldern, Rückprüfung aller gebundenen Felder (geänderte = Ziel, übrige unverändert,
  Lock nach obiger Regel); Abweichung = unklarer Ausgang, keine Wiederholung.
- Tickets im Status `close*`, `pending*` und Merge-/Entfernt-Status: keine Feldänderung.
  Wird ein Ticket zwischen Vorschau und Ausführung geschlossen, bricht die erneute Prüfung
  vor dem PATCH ab.

## Betreiberentscheidungen (23.12.2026)

1. **Mehrere Felder in einem Plan.** Ein Plan darf Queue, Priorität, Typ, Besitzer und
   Verantwortlichen gemeinsam ändern. Folge aus den Belegen oben: Das Backend setzt die
   Felder nacheinander, ein Fehler mittendrin kann Teiländerungen hinterlassen. Die
   Rückprüfung muss deshalb je Feld ausweisen, was gesetzt wurde; jede Abweichung ist ein
   unklarer Ausgang ohne Wiederholung und ohne Ersatzplan.
2. **Queue, Besitzer und Verantwortlicher gleich im ersten Schritt**, zusammen mit Priorität
   und Typ. Die Vorschau nennt die möglichen Benachrichtigungen an Agenten ausdrücklich; sie
   lassen sich über die API nicht unterdrücken.
3. **Geschlossene Tickets ablehnen.** Keine Feldänderung an Tickets in einem `close*`-Status;
   damit entfällt das Entsperren durch den Schließstatus. „Owner 1 erzwingt Entsperren“ (siehe
   Belege) bleibt davon unberührt und ist in Schritt 0 bzw. über die Owner-Allowlist zu klären.

Diese Entscheidungen legen den Umfang fest. Sie sind keine Live-Freigabe und ersetzen
Schritt 0 nicht.

## Schritt 0 (vor dem Bauen, auf dem Testsystem)

- Reale Stammdaten lesen: Queues, Prioritäten, Typen, Agenten mit IDs und Gültigkeit.
- Rechte des Schreibkontos prüfen: `PATCH /tickets/{id}` (UPDATE auf `/tickets` bzw.
  `Base::Ticket`) und Leserechte auf die Stammdaten-Routen.
- Die vorhandene Statusänderung (0.9) einmal live testen – sie nutzt denselben PATCH und
  ist bisher nur synthetisch belegt.
- Prüfen, ob im Testsystem Benachrichtigungen per Mail aktiv sind.

## Umsetzung (24.12.2026)

Am 24.12.2026 im Gespräch mit dem Betreiber gewählt (er wollte von der Vorabprüfung von
Hand entlastet werden; Bestätigung mit dem Merge): Schritt 0 wird nicht vorab erledigt,
sondern mit dem ersten Live-Lauf des neuen Werkzeugs. Das ist eine bewusste Ausnahme von
„Keine Arbeit umsonst“; das Risiko (Nacharbeit an der Zielprüfung, falls echte Antworten vom Quelltext
abweichen) ist benannt und in der [Bedienung](../../ticket-field-changes.md#live-test-auf-dem-testsystem)
als offener Test geführt.

Abweichungen vom Vorschlag oben:

- **Namen der Ziel-Listen:** `KIX_WRITE_ALLOWED_TARGET_QUEUE_IDS`, `…_TARGET_PRIORITY_IDS`,
  `…_TARGET_TYPE_IDS`, `…_TARGET_OWNER_IDS`, `…_TARGET_RESPONSIBLE_IDS`. Die im Vorschlag
  genannten Namen ohne `TARGET` gibt es schon seit 0.7 mit anderer Bedeutung (welche Tickets
  angefasst werden dürfen).
- **Benutzer 1** ist als Besitzer und Verantwortlicher ausgeschlossen (Entsperren).
- **Benutzer müssen Agenten sein** (`IsAgent` 1), zusätzlich zur Gültigkeit.
- Opt-in-Modul `ticket_fields`; Workbench und Desktop-Paket sind im selben Pull Request
  ergänzt (Operation `set_fields`, Schalter und fünf Ziel-Listen im Dialog).
- Ablage und lokale Freigabe über das vorhandene `kix-write`; die Zielsperre je Ticket ist
  dieselbe wie bei Statusänderungen, damit sich beide PATCH-Arten gegenseitig ausschließen.
- Die Sperre muss nach der Änderung unverändert sein. Ob ein Besitzerwechsel sie in KIX
  verändert, ist nicht belegt; falls ja, meldet der erste Live-Lauf „uncertain“ und die
  Regel wird nach Befund angepasst.

