# Kontaktreferenzen in Asset-Attributen lesen (D2a, opt-in)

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
`KIX_ASSET_FIELDS`, Identifikation und Abgleich nicht unterstützt. Ohne Writer-Kontaktprofil
blockieren vorhandene nicht leere Kontaktwerte Asset-Updates weiterhin.

## Schreiben (D2b)

Kontaktreferenzen werden über die bestehenden Asset-Werkzeuge geschrieben
(`kix_validate_asset*`, `kix_prepare_asset*`, `kix_create_asset`, `kix_update_asset`), mit
derselben Vorschau und lokalen Freigabe. Argument je Contact-Feld:

- Feld mit CountMax 1: `{"contact_id": 42}`
- Feld mit CountMax 2 bis 25: `{"contact_ids": [42, 43]}` – die vollständige neue Liste
  (1 bis CountMax eindeutige IDs, Reihenfolge zählt); sie ersetzt die bisherige Liste.

Keine Namens-, E-Mail- oder Loginauflösung und kein Leeren. Je Asset höchstens 20 Contact-Felder
und 40 Kontaktreferenzen.

Writer-Profil in der privaten `.env.write`, standardmäßig leer; jeder Pfad muss zusätzlich in
`KIX_WRITE_ASSET_FIELDS` stehen:

```sh
KIX_WRITE_ASSET_FIELDS={"4":["General.Vendor","General.Owner"]}
KIX_WRITE_ASSET_CONTACT_FIELDS={"4":{"General.Owner":{"contact_ids":[42,43]}}}
```

- Vor dem Plan und erneut vor dem POST prüft der Writer **jeden nicht leeren** Contact-Wert
  des Assets – neu gesetzte und unverändert erhaltene – gegen die `contact_ids` und per
  `GET /contacts/{id}` (nur `Contact.ID`, `Contact.ValidID`) auf **ValidID 1**. 403/404 und
  ungültige Kontakte blockieren ohne Schreiben; 401 und andere Fehler brechen ab.
- Grund: Laut Backend-Quelltext validiert KIX Contact-Werte beim Versions-Update nicht; die
  Prüfung im Client ist dann die einzige.
- Die Vorschau zeigt unter `contact_changes` vorher/nachher je Feld eine Liste mit nur ID,
  ValidID und Status. Eine unveränderte Liste gilt nicht als Änderung.
  Rückprüfung nach dem POST vergleicht die ID logisch (Zahl oder Dezimalstring).
- Unterstützt: Contact-Blätter mit CountMax 1 bis 25 ohne Unterfelder unter einfachen
  Dummy-Gruppen (z. B. das Standardfeld „Assigned Contact“ der Klasse Computer mit CountMax 25).
  Das Lesen (D2a) bleibt auf einen Wert beschränkt.
- Das Schreibkonto braucht Leserecht auf `/contacts` ([KIX vorbereiten](kix-account-setup.md)).
- Workbench/Desktop-Paket bieten D2b noch nicht an (Profil dort leer).

Entwurf und Belege: [D2b-Entwurf](superpowers/specs/2026-12-17-asset-contact-writes-design.md),
[API-Analyse](kix-api-analysis.md).
