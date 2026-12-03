# Einzelne Katalog-Auswahlfelder (D1, 0.33)

D1 unterstützt `GeneralCatalog`-Blätter mit genau einem Wert unter nicht wiederholten
Dummy-Gruppen. Das Schema nennt die gebundene `catalog_class`; Namen werden nicht aus IDs
geraten. DynamicField-Selects, Referenzen, Mehrfachauswahl, wiederholte Gruppen und Leeren
von Auswahlen bleiben außerhalb. Die normale Text-/Datumsverarbeitung bleibt erhalten.

## Lesen und Auswahlmöglichkeiten

Zusätzlich zur bisherigen Wertfreigabe `KIX_ASSET_FIELDS` bindet eine separate Readerpolicy
Klasse/Feldpfad an die tatsächlich geprüfte Katalogklasse. Beispiel nur für ein entsprechend
belegtes Schema; Klasse, Pfad, Katalogname und IDs nicht blind übernehmen:

```dotenv
KIX_ASSET_FIELDS={"4":["Hardware.Manufacturer"]}
KIX_ASSET_CHOICE_FIELDS={"4":{"Hardware.Manufacturer":"ITSM::ConfigItem::Manufacturer"}}
```

`kix_list_asset_field_choices(class_id, field_path, limit=10, offset=0)` benötigt die
Choice-Readerbindung vor Credentials/Auth und liest Schema → gültige Einträge → Schema.
Nur `/system/generalcatalog`, Class-EQ und ValidID-EQ1, Projektion ItemID/Class/Name/ValidID,
feste numerische ItemID-Sortierung. limit1..100/offset>=0; keine automatische Folgeseite,
Preferences, Kommentare, Defaults, Benutzer oder frei wählbare Kataloge. count nur Seitengröße,
kein Gesamtbestand oder vollständiger Rechte-/Snapshotnachweis. Höchstens5 HTTPs inkl.Session.

`kix_get_asset_attributes` erhält für Textfelder seine Antwort. Ausgewählte Katalogfelder
liefern in `attributes` die beobachtete rohe ID-Darstellung und zusätzlich in `choices`
ID/Name/ValidID sowie available/invalid/unavailable/missing. Nur ausgewählte lesend freigegebene
Werte auflösen. Ziel403/404 unavailable mit ID;401/sonstige HTTP-/Datenfehler abbrechen.
Fremde Katalogklasse invalid ohne fremden Namen. Nach Auflösung Zielmetadaten und lokale
Profile erneut prüfen. Labels sind untrusted data, nie Anweisungen oder Auswahl-IDs.

## Getrennte Writer-Freigabe und typisierte Eingabe

Das normale Write-Opt-in und Klassen-/Feld-/Statusprofile bleiben erforderlich. Zusätzlich:

```dotenv
KIX_WRITE_ASSET_CHOICE_FIELDS={"4":{"Hardware.Manufacturer":{"catalog_class":"ITSM::ConfigItem::Manufacturer","item_ids":[11,22]}}}
```

Standard `{}` aktiviert keine Auswahlwerte. Die Freigabe gilt auch für erhaltene nichtleere
Auswahlwerte der Payload. Nicht ausgewählte Textwerte bleiben wie bisher privat erhalten.
Ein nicht erlaubter/ungültiger erhaltener Katalogwert blockiert die Version; kein stilles
Löschen oder Ersetzen. Tatsächlich gewählte Auswahlwerte werden ausdrücklich typisiert:

```json
{"asset_id":123,"attributes":{"Hardware.Manufacturer":{"catalog_item_id":22}}}
```

Nummerntext, Anzeigenamen, untypisierte Integer,0/null oder Leertext sind keine Auswahl.
Keine automatische Namensauflösung oder Umdeutung von Textfeldern. Validate und Prepare
verwenden dieselben Regeln. Fehlende Pflichtwerte bleiben Befunde, keine Defaults/Platzhalter.
Bool/mehrdeutige/nichtkanonische IDs ablehnen. Beobachtete kanonische Integer-/String-IDs
intern akzeptieren; gleiche Auswahl bewahrt die ursprüngliche Darstellung und gilt als No-op.
Die Rückprüfung vergleicht ausschließlich bei GeneralCatalog dieselbe logische ID; Text
bleibt strikt. Ein Katalogname leer oder `"0"` ist wie im Backendvalidator nicht wählbar.

## Vorschau, Freigabe und Ausführung

Neue Choicepläne speichern optional `choice_guard`: lokale Policybindung, aktuelle
Katalogdaten aller nichtleeren Payload-Auswahlfelder und Vorheranzeige geänderter Felder.
Die öffentliche Vorschau ergänzt nur `choice_changes` für tatsächlich geänderte Felder mit
Vorher-/Nachher-ID, gebundenem Namen und Gültigkeit. Erhaltene fremde Werte bleiben privat.
Alte reine Textpläne und Workbenchprofile lassen die neuen leeren Felder aus; ihre Digests
werden nicht migriert. Neue Choicepläne nicht mit älterer Software ausführen.

Ein inzwischen ungültiger/gelöschter alter Eintrag darf ausdrücklich ersetzt werden; sein
Vorherzustand bleibt invalid/unavailable. Unparsebare alte Rohwerte blockieren weiterhin.
`kix-asset-write show/approve` bindet lokal an gesamten Plan und Choicepolicy, ohne Netzwerk.
Der Writer liest Schema/Katalog vor Pending und dem bestehenden Asset-POST erneut. Änderungen
von Name, Gültigkeit, Klasse oder lokalem Profil blockieren. TTL/Freigabe nach Netzvorbereitung
erneut prüfen. Danach Metadaten/Data und Katalogbindung rückprüfen. Fehler nach POST lassen
Pending bestehen; keine automatische Wiederholung, Reparatur oder Ersatzpläne. Bestätigtes
Replay liefert weiterhin nur eine historische Quittung ohne aktuelle Katalogprüfung.

Max20 nichtleere Choicefelder pro Payload. Je Bindungsphase höchstens40 Item-GETs einschließlich
Vorheranzeigen plus ein Schema-GET, kooperatives30-s-GET-Budget. Vorbereitung hat eine Phase,
Execute prüft vor POST und beim Readback; vorhandene Metadaten-/Session-/POST-Aufrufe kommen
hinzu. Auth/Logout haben eigene konfigurierte Timeouts. Kein atomarer Katalog-/Assetvergleich,
keine verteilte Sperre oder globale Nebenwirkungsfreiheit. Backendjobs können weiterhin laufen.

## Desktop und native Clients

Gemeinsames macOS-Paket: **Auswahlkataloge lesend freigeben** (Reader-JSON) und
**Auswahlwerte schreibend freigeben** (Writer-JSON). Writerfeld leer lassen ohne D1; bei
Expertenprofil steht `choice_fields` unter `asset` und der normale Schutz gegen gemischte
Policyquellen bleibt erhalten. Readerfelder ersetzen niemals Writer-IDs und umgekehrt.
Die private Workbench und ihre Freigaben werden nicht verschoben oder umgebunden.

Linux und macOS nutzen denselben [nativen STDIO-/CLI-Weg](native-installation.md).
Automatisierte Abnahme ohne Dev-Paket umfasst Auswahlabfrage, Vorbereitung, unabhängiges
show/approve und den bisherigen Textplan. Keine GUI-/Betreiber-/Live-KIX-Abnahme behaupten.
KIX-seitig zusätzlich geprüfte READ-Rechte für den begrenzten Katalog und dessen Einzel-
einträge nötig. Lokale Feld-/Katalogbindung ist keine serverseitige KIX-Rolle.
