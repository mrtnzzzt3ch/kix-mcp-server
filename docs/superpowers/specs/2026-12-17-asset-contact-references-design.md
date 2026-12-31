# D2a: einzelne Kontaktreferenzen in Asset-Attributen lesen

Entwurf im Abendlauf 17.12.2026 nach Martins Reihenfolge „D – weitere Attributtypen“.
Kleinster abgrenzbarer Schritt nach D1: **nur lesen**, keine neue KIX-Route, kein Writer.

## Umfang

- Attributtyp `Contact` (Backend-Typmodul, siehe [API-Analyse](../../development/kix-api-analysis.md)):
  gespeicherter Wert ist die Kontakt-ID, ohne Typaufbereitung bei der Ausgabe.
- Neues Leserprofil `KIX_ASSET_CONTACT_FIELDS` (JSON `{"<ClassID>": ["Pfad", …]}`),
  standardmäßig leer, gleiche Grenzen wie `KIX_ASSET_FIELDS` (≤10 Klassen, 1–20 Pfade).
  Getrennt von `KIX_ASSET_FIELDS`, weil Contact dort weiterhin „nicht unterstützt“ bleibt und
  dadurch Writer, Identifikation, Abgleich und Prepare-Update unverändert blockieren.
- `kix_get_asset_attributes` ergänzt bei konfigurierter Klasse `contact_references`:
  `{Pfad: {"status": "set"|"empty"|"invalid", "contact_id": int|null}}`.
  `invalid` gibt den Rohwert nicht aus. Klassen nur im Kontaktprofil liefern `attributes: {}`.
- Konfigurierter Pfad muss in der gebundenen Versionsdefinition existieren, Typ `Contact`,
  CountMax 1, ohne Unterfelder und ausschließlich unter einfachen Dummy-Gruppen (CountMax 1)
  liegen. Sonst Fehler ohne Wertausgabe (wie bei nicht unterstützten `KIX_ASSET_FIELDS`).
- Wertvertrag: positive Integer oder kanonische positive Dezimalstrings ohne führende Null,
  höchstens 10 Stellen → `set`; fehlend/null/"" → `empty`; alles andere → `invalid`.
- Keine Namensauflösung, keine zusätzlichen GETs, keine Includes; Kontaktdetails nur über
  das bestehende, separat gegatete `kix_get_contact`.
- Kontextmodus: Schlüssel ausdrücklich in `READER_KEYS`. CMDB-Profil (0.35) kennt keine
  Kontaktreferenzen und liefert dafür fest `{}` → dort abgeschaltet. Desktop-Dialog erhält
  kein neues Feld (bewusst später; dort ebenfalls abgeschaltet).

## Nicht im Umfang

Schreiben (D2b), Organisation-/User-/Ticket-/CIClassReference-Typen, Mehrfachwerte,
wiederholte Gruppen, Kontaktsuche oder -auswahllisten, Desktopdialog, Live-Tests.

## Gegenargumente und Risiken (Advocatus Diaboli)

- Nutzen ohne Writer gering? – Ja, eingeschränkt. Dafür ist der Wertvertrag (ID-Form,
  leer/ungültig) die Grundlage für D2b und kann ohne Schreibrisiko geprüft werden.
- Personenbezug: Eine Kontakt-ID verknüpft Asset und Person. Deshalb eigenes leeres Opt-in
  und keine automatische Namensauflösung; Rechte für Kontakte prüft KIX bei `kix_get_contact`.
- Eine ausgegebene ID beweist weder Existenz noch Gültigkeit noch Sichtbarkeit des Kontakts
  (Backend validiert nur beim Schreiben). So dokumentiert; kein `valid`-Status erfunden.
- JSON-Typ der ID nicht live belegt → beide kanonischen Formen akzeptieren, sonst `invalid`.
- Organisation wäre fachlich ebenso naheliegend, hat aber kein Backend-`ValidateValue`;
  ein späterer Writer müsste dort Gültigkeit selbst sichern. Daher Contact zuerst.

## Ausblick D2b (nicht beauftragt)

Writerprofil `KIX_WRITE_ASSET_CONTACT_FIELDS` mit expliziten Kontakt-ID-Listen, typisiertes
Argument `{contact_id: positive int}`, optionaler Planguard analog `choice_guard` mit frischer
GET /contacts/{id}-Prüfung (ID/ValidID) vor POST und Rückprüfung. Alte Digests unverändert.
Benötigt eigenen Entwurf/Freigabe und Betreiberprüfung der Kontaktrechte des Writers.
