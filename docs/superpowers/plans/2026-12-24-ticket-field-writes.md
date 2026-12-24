# Plan: Ticketfelder ändern

Zum [Entwurf](../specs/2026-12-20-ticket-field-writes-design.md). Ein Thema je Pull Request.

## Schritt 1: Kern

- [x] Tests zuerst: `tests/test_ticket_fields.py` (Vorschau, Ablehnungen, Drift, unklare
  Ausgänge, Freigabeprüfung, Ablauf, gespeicherte Formen, CLI, Workbench-Sperre).
- [x] Modelle `models/ticket_fields.py`, Vorschlag/Vorschau in `models/write_plans.py`;
  `fields_receipt` wird leer ausgelassen, alte gespeicherte Pläne bleiben bytegleich.
- [x] Client `api/ticket_fields.py`: vier feste Einzel-GETs, PATCH mit höchstens fünf Feldern.
- [x] Ablauf `writes/ticket_fields.py`, Prüfung in `writes/service.py`, Schalter und
  Ziel-Listen in `writes/config.py`.
- [x] Opt-in-Modul `ticket_fields` mit zwei Werkzeugen; Modulgrenze 18.
- [x] Doku: Bedienung, API-Analyse, Konto-/Schreibeinrichtung, Module, Roadmap, AGENTS.md.

## Schritt 2: Live-Test (Betreiber, Testsystem)

- [ ] Ablauf nach [Bedienung](../../ticket-field-changes.md#live-test-auf-dem-testsystem):
  zuerst nur Priorität oder Typ (keine Benachrichtigung), dann Queue/Besitzer/Verantwortlicher.
- [ ] Befund in API-Analyse und Integrationsnachweis eintragen; Zielprüfung oder Sperrregel
  nur anpassen, wenn der Befund es verlangt.

## Schritt 3: Workbench und Desktop-Paket (vorgezogen, gleicher Pull Request)

Auf Wunsch des Betreibers vor den Live-Test gezogen, damit dieser aus Claude Desktop mit
einem Auftrag und einer Freigabe im Helfer laufen kann. Preis: Zeigt der Live-Test eine
abweichende Antwortform, ist der Client zu korrigieren; Profil und Dialog tragen nur ID-Listen
und sind davon nicht betroffen.

- [x] Tests zuerst: `tests/test_desktop_ticket_fields.py`.
- [x] Operation `set_fields` und `ticket.allowed_target_*_ids` im Workbench-Profil.
- [x] Schalter und fünf Ziel-Listen im Paketdialog und Manifest; Modul im Paketprozess.
- [x] Dialog baut die Ticketrichtlinie je Operation auf, ohne Ziel-Listen anderer
  Operationen zu verlieren.
