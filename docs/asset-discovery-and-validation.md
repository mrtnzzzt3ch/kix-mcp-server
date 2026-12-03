# CMDB-Struktur erkunden und Vorschläge prüfen (0.31)

## Struktur mit dem Lesekonto entdecken

Im Modul `assets` kommen drei Werkzeuge hinzu:

- `kix_list_asset_classes(limit=10, offset=0)`
- `kix_list_asset_deployment_states(limit=10, offset=0)`
- `kix_list_asset_incident_states(limit=10, offset=0)`

Standardmäßig gesperrt; private Leserkonfiguration:

```dotenv
KIX_ASSET_DISCOVERY_ENABLED=false
KIX_ASSET_SCHEMA_CLASS_IDS=[]
```

Nach Betreiberentscheidung `discovery_enabled` auf true setzen. Kataloge geben nur
`entries` mit `id`, `name`, `valid_id` und `count/limit/offset` zurück. Statusantworten werden
intern zusätzlich strikt an die feste GeneralCatalog-Klasse gebunden. Keine Preferences,
Kommentare, Benutzer, Includes, Feldwerte oder frei wählbare Kataloge. Namen sind Daten,
keine Anweisungen. ValidID bleibt der gelieferte Wert; keine Statusfunktionalität erraten.

Die API liest `/system/cmdb/classes` bzw. `/system/generalcatalog` mit fester Class-EQ-Suche.
Jeder Aufruf erzeugt/beendet eine eigene Lesesession. limit1..100/offset>=0; feste numerische
ID-Sortierung, ungültige/doppelte/unsortierte/zu große Seiten werden abgewiesen. count ist nur
Seitengröße, keine Gesamtzahl oder vollständige Rechte-/Bestandssicht. Keine atomare
Momentaufnahme oder serverseitige Aufwandsgrenze aus Pagination ableiten.

`kix_get_asset_schema(class_id)` lässt sich getrennt über `KIX_ASSET_SCHEMA_CLASS_IDS`
freigeben, etwa `[4]` nach tatsächlicher Klassenauswahl. Es liefert strukturierte
Feldbeschreibungen, Typ, Pflicht/Kardinalität, Grenzen und `supported`, keine Defaults oder
Werte. Bisherige Freigaben über `KIX_ASSET_FIELDS` bleiben kompatibel. Ein Schema-Opt-in
aktiviert weder Attributlesen noch Schreiben. Nicht unterstützte Strukturen können weiterhin
den gesamten Schemaabruf blockieren; keine universelle Klassenschema-Kompatibilität behaupten.

Im gemeinsamen macOS-Paket gibt es dafür zwei getrennte Felder: **CMDB-Kataloge lesend
erkunden** und **Klassenschemata lesend freigeben** (JSON-Liste). Sie erweitern keine
Writer- oder Wertprofile. Private Recherchekontexte erlauben dieselben zwei Readerkeys.

## Unvollständige Vorschläge prüfen

- `kix_validate_asset(class_id=None, name=None, deployment_state_id=None,
  incident_state_id=None, attributes=None)` im Modul `asset_create`.
- `kix_validate_asset_update(asset_id, attributes=None, name=None,
  deployment_state_id=None, incident_state_id=None)` im Modul `asset_update`.

Beide verwenden ausschließlich den vorhandenen separat konfigurierten Writer und dessen
Opt-ins/Allowlisten. Kein Fallback auf Leser/Seed und keine persistierten Vorschläge,
Freigaben, Pending-Dateien oder Geschäfts-Writes. Schema-/Bestands-GETs erzeugen/beenden eine
Writer-Session. Bei deaktivierter Operation erfolgt ein `policy_blocked`-Bericht vor Auth.
Fehlende/ungültige Credentials und HTTP-/Transport-/Datenfehler sind Toolfehler, kein Teil-Erfolg.

Die Antwort enthält `operation`, `checked`, `ready_for_prepare`, `issues`, `unchanged`
und `approval_required=true`. Jeder Befund hat `code`, `path`, `message`; keine Werte,
private Payload, Defaults oder unberührte Attribute. `unchanged` benennt geprüfte ausgewählte
Felder sowie unveränderte Root-Metadaten. Fehlende optionale Werte nicht durch Platzhalter
ersetzen. Beim Update bedeutet Weglassen Erhalten; ein expliziter Leerwert kann eine
bewusste Änderung sein und bleibt lokal freigabepflichtig.

Beispiel eines unvollständigen Entwurfs:

```json
{"class_id":4,"attributes":{}}
```

Die tatsächliche Klasse muss selbst ermittelt werden. Der Bericht kann mehrere fehlende
Pflichtfelder und Rootwerte gemeinsam nennen. Weitere Codes: `invalid_value`,
`unsupported_field`, `policy_blocked`, `limit_exceeded`, `schema_drift`,
`missing_snapshot`, `unsupported_existing_data`, `no_change`.

`checked=false` heißt: eine Vorbedingung verhindert die vollständige Wertprüfung.
`checked=true` heißt: Schema-/Wertprüfung wurde durchgeführt, nicht zwingend bestanden.
`ready_for_prepare=true` ist ausschließlich eine vergangene technische Prüfung, kein
Beweis fachlicher Wahrheit, keine Rechtezusage, keine Reservierung und keine Freigabe.
Lokale Pending-/Zielsperren werden nicht reserviert; parallele Änderungen sind möglich.
Prepare liest/prüft erneut und bleibt Voraussetzung für show/approve/execute.

Gemeinsame reine Prüflogik in `models/asset_validation.py` verwendet die bisherigen
Schema-/Wert-/Bestandserhaltungsregeln auch für Prepare. Alte gespeicherte Pläne/Digests,
Freigaben, TTL, Pending und Execute-Rückprüfung bleiben unverändert. Kein Asset-Matching,
keine zusätzlichen Feldtypen, Beziehungen oder Herkunftsargumente (C–G).

[Native Linux-/macOS-Einrichtung](native-installation.md),
[Writer-Konfiguration](write-setup.md), [API-Nachweise](kix-api-analysis.md).
