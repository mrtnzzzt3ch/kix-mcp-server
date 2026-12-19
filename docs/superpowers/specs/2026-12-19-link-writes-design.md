# F1: Verknüpfungen schreiben (Ticket–Asset, Asset–Asset)

Entwurf vom 19.12.2026, erster Schritt des Roadmap-Schwerpunkts „Schreibfunktionen
aufholen“. Noch kein Code. Belege aus kix-backend `b048c26` (über raw.githubusercontent.com
gelesen, nicht live verifiziert).

## Belege

- [LinkCreate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/LinkCreate.pm):
  `POST /links` mit `Link` = {`SourceObject`, `SourceKey`, `TargetObject`, `TargetKey`, `Type`}
  (alle Pflicht). Vor dem Anlegen: `_CheckLink`, danach `LinkSearch` mit denselben Werten;
  vorhandener gleicher Link → `Object.AlreadyExists`. Erfolg liefert `LinkID`.
- [Link/Common `_CheckLink`](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/Common.pm):
  `PossibleTypesList(Object1, Object2)` muss den Typ enthalten, sonst `BadRequest`;
  Selbstverknüpfung abgelehnt; unbekanntes Source-/TargetObject abgelehnt.
  **Folge:** Die Typprüfung leistet das Backend selbst; `GET /links/types` (bekannter
  `TypeLookup`-INSERT, siehe E1) ist für F1 nicht nötig.
- [LinkDelete](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/LinkDelete.pm):
  `DELETE /links/{LinkID}` (Liste möglich); keine Prüfung, ob der Link zu einem bestimmten
  Objekt gehört.

## Umfang F1

- Zwei Operationen im bestehenden Writer-Muster (Vorschau → lokale Freigabe → Ausführung →
  Rückprüfung, 15-Minuten-TTL, Pending vor POST, keine automatischen Wiederholungen):
  - `kix_prepare_link` / `kix_create_link`: genau ein Link; Objektpaare nur
    Ticket–ConfigItem und ConfigItem–ConfigItem.
  - `kix_prepare_link_removal` / `kix_remove_link`: genau ein vorhandener Link, an Quelle,
    Ziel, Typ und LinkID gebunden.
- Writer-Konfiguration: eigener Schalter `KIX_WRITE_LINKS_ENABLED` (Standard aus) und
  Allowlist `KIX_WRITE_LINK_TYPES` je Objektpaar (Typnamen wie vom Backend geliefert).
- Vorschau liest frisch: Quelle und Ziel per Einzel-GET (Existenz, Leserecht), vorhandene
  Links per bestehendem `GET /links` mit fester Objektbindung (Duplikat → kein Plan).
- Ausführung: erneute Prüfung unter Plansperre, `POST /links`, Rückprüfung per
  `GET /links/{LinkID}` auf exakt Quelle/Ziel/Typ. Entfernen: LinkID vorher frisch lesen und
  gegen den Plan prüfen, erst dann `DELETE`; Rückprüfung 404.
- Ausgabe in der Vorschau: beide Objekte mit Nummer/Name, technische Richtung und Typname;
  Freigabehelfer zeigt dasselbe.

## Bewusst ausgeschlossen (F1)

- Fachliche Richtungsnamen und Typkatalog (E2), Massenoperationen, rekursive Graphen,
  andere Objektarten (Kontakt, Organisation, FAQ), Ändern eines Links (nur entfernen + neu).

## Gegenargumente und Risiken (Advocatus Diaboli)

- *DELETE ist nicht objektgebunden:* Eine falsche LinkID löscht einen fremden Link.
  Gegenmittel: LinkID nur aus frischem, objektgebundenem Lesen übernehmen und vor dem
  DELETE erneut gegen Quelle/Ziel/Typ prüfen.
- *Richtung ist nicht Semantik:* Bei gerichteten Typen kann Quelle/Ziel vertauscht werden.
  Ohne E2 zeigt die Vorschau nur die technische Richtung – der Betreiber muss sie bewusst
  freigeben. Alternative: E2 vorziehen; dagegen spricht der belegte INSERT bei `/links/types`.
- *`ObjectLookup`-Nebenwirkung* (siehe E1) betrifft auch Schreiben; nur für die zwei
  zugelassenen Objektnamen, die in jeder KIX-Installation vorhanden sein sollten.
- *Rechte:* Das Writer-Konto braucht Lese- und Schreibrechte auf Links sowie Leserechte
  auf beide Objekte; fehlende Rechte blockieren vor dem POST.
- *Nicht live belegt:* Antwortform von `GET /links/{LinkID}` und Typnamen des Testsystems
  werden im ersten Live-Test auf dem Testsystem geprüft.

## Live-Abnahme (Testsystem)

1. E1 live (`asset_links`) vorab.
2. Ticket–Asset-Link anlegen, Duplikat abgewiesen, Rücklesen über beide Lesewerkzeuge.
3. Asset–Asset-Link anlegen und wieder entfernen, inklusive veralteter LinkID (Abbruch).

## Offene Entscheidungen

1. Entfernen schon in F1 oder erst später (Empfehlung: in F1, sonst bleiben Testlinks hängen).
2. Allowlist der Typnamen je Paar statt freier Typwahl (Empfehlung: Allowlist).
