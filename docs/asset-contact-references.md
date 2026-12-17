# Kontaktreferenzen in Asset-Attributen lesen (D2a, Entwurf)

D2a gibt einzelne Attribute des KIX-Typs `Contact` als gespeicherte Kontakt-ID aus. Es gibt
**keinen Writer**, keine Namensauflösung und keine zusätzliche KIX-Abfrage: verwendet werden
nur die bestehenden Asset- und Versionsabrufe von `kix_get_asset_attributes`.
Belege: [API-Analyse D2a](kix-api-analysis.md), Entwurf:
[D2a](superpowers/specs/2026-12-17-asset-contact-references-design.md).

## Einrichtung

Standardmäßig aus. Eigenes Leserprofil, getrennt von `KIX_ASSET_FIELDS`; Klasse und Pfad
vorher mit `kix_get_asset_schema` prüfen (Feld mit `input_type` `Contact`):

```dotenv
KIX_ASSET_CONTACT_FIELDS={"4":["General.Owner"]}
```

Unterstützt: genau ein Wert (CountMax 1), ohne Unterfelder, ausschließlich unter nicht
wiederholten Dummy-Gruppen. Andere Konstellationen brechen ohne Wertausgabe ab. Höchstens
10 Klassen und je 1–20 Pfade. Im Recherchekontext ist der Schlüssel in `reader.env` erlaubt;
mit CMDB-Profil (0.35) und im Desktop-Paketdialog ist D2a derzeit nicht verfügbar.

## Ausgabe

```json
"contact_references": {"General.Owner": {"status": "set", "contact_id": 42}}
```

- `set`: positive ganze Zahl oder kanonischer Dezimalstring (≤ 10 Stellen).
- `empty`: Wert fehlt, null oder leer.
- `invalid`: jede andere Form; der Rohwert wird nicht ausgegeben.

Eine ID beweist weder, dass der Kontakt existiert, gültig ist, noch dass der Leser ihn sehen
darf – KIX prüft Kontakte nur beim Schreiben. Details bei Bedarf gesondert über
`kix_get_contact` abrufen (eigene Rechteprüfung, minimale Projektion). Ist die Klasse nur im
Kontaktprofil eingetragen, bleibt `attributes` leer. Contact-Felder bleiben für
`KIX_ASSET_FIELDS`, Identifikation, Abgleich und alle Schreibabläufe nicht unterstützt;
vorhandene nicht leere Kontaktwerte blockieren Asset-Updates weiterhin.

## Schreiben (D2b, Entwurf)

Noch nicht verfügbar. Entwurf und Belege: [D2b-Entwurf](superpowers/specs/2026-12-17-asset-contact-writes-design.md),
[API-Analyse](kix-api-analysis.md). Eine Variable `KIX_WRITE_ASSET_CONTACT_FIELDS` existiert
noch nicht und wird bis zur vollständigen Umsetzung nicht ausgewertet.
