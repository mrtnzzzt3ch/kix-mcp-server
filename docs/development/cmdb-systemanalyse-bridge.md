# Systemanalyse → gebundener, lesender Asset-Abgleich 0.21

> Historisches Integrationsbeispiel/Kompatibilität0.20–0.22; kein allgemeiner Produktvertrag.
> Maßgeblich ist die [Produktgrenze](project-boundaries.md). Bestehende Schutzregeln bleiben gültig.
> Seit0.24 ist der YAML-Konverter [separat installierbar](source-neutrality.md).

KIX führt die CMDB, GitLab hält Nachweise. Dieser Schritt exportiert ausgewählte Felder
des Systemanalyse-CI-YAML-Entwurfs und vergleicht sie mit **einem ausdrücklich zugeordneten
bestehenden Asset**. Er legt kein Asset an, schreibt keine Version, ändert keine Rechte,
erzeugt keinen Schreibplan und erteilt keine Freigabe. Die MCP-Registry bleibt unverändert.

## Drei getrennte Grenzen

```mermaid
flowchart LR
  Y[CI-YAML] --> E[Offline-Export]
  R[Digestgebundener Review] --> E
  E --> M[Vertrag-1-Manifest]
  M --> C[Lesender Vergleich]
  B[Explizite Asset-Bindung] --> C
  K[KIX: freigegebene Attribute] --> C
  C --> D[Privater Delta-Bericht]
  D -. spätere Phase .-> W[Bestehende Schreibvorschau und lokale Einzelfreigabe]
```

Die lokale Review-/Binding-Datei ist eine Herkunfts-/Zuordnungsdeklaration, keine
KIX-Geschäftsschreibfreigabe und kein unabhängig bewiesener Identitätsnachweis.

## Offline-Export aus dem tatsächlichen Entwurfsformat

```sh
mkdir -m 700 .kix-cmdb-intake
uv run --frozen kix-cmdb export-systemanalyse \
  docs/examples/systemanalyse-ci.yml \
  --review docs/examples/systemanalyse-review.json \
  --output .kix-cmdb-intake/export.json
uv run --frozen kix-cmdb inspect .kix-cmdb-intake/export.json
```

Die [YAML](../examples/systemanalyse-ci.yml), der [Review](../examples/systemanalyse-review.json),
der [erwartete Export](../examples/systemanalyse-export.json) und die
[Binding-Vorlage](../examples/systemanalyse-binding.json) sind ausschließlich synthetisch.
Zahlen/Pfade/Hostnamen sind Beispiele, keine Produktkonstanten oder echte Pilotzuordnung.
Die Binding-Vorlage mappt nur Modell/Betriebssystem; der zusätzliche FQDN-Fact bleibt
bewusst ungemappt und wird im Vergleich nur gezählt.
Ein wiederholter Lauf benötigt einen neuen Ausgabepfad; bestehende Dateien werden nicht ersetzt.

Der Review bindet die **exakten YAML-Bytes** per source_sha256. subject.key muss ci.slug
entsprechen. field_map wählt maximal16 eindeutige Quellpfade unter ci mit maximal3 Schlüsseln.
Keine automatische deutsche/englische Feldzuordnung, keine Klassen-/Statusableitung aus
„rechner“, „VM“ oder „produktiv“. Nicht ausgewählte Daten verbleiben im GitLab-Nachweis.

Bekannte Werte benötigen explizite strukturierte G/A-Evidence mit Quelle/Zeit samt Offset.
Freitext-G/A wird nur klassifiziert, niemals als Belegdatum geparst. Bekannte Marken dürfen
nicht umgedeutet werden; nackte Skalare benötigen ebenfalls eine explizite neue Deklaration.
O/null/leere Werte werden zu O/null, nie zu Löschanweisungen. Ein Review darf aus einem
unbekannten Quellwert keinen bekannten Wert machen. Nicht vorhandene ausgewählte Pfade
und ungeeignete Werttypen brechen den Export ab, statt still unter den Tisch zu fallen.

Ausgewählte Zahlen/Datumswerte nicht still in Text umwandeln: erforderlichenfalls im
Producer als Text exportieren und deklarieren. Das gilt beispielsweise für Versionsstrings
und YAML-implizite Date-Werte. Quellnachweise werden weiterhin nicht auf Wahrheit geprüft.
Source.revision im normalisierten Manifest ist `sha256:<YAML-Digest>`, kein behaupteter Git-SHA;
Review- und Exportdigest werden separat in der öffentlichen Summary ausgegeben.

**Beziehungen sind zurückgestellt:** Der Export meldet deferred_relation_count, setzt aber
manifest.relations=[] und importiert weder Kanten noch ihre weiteren Attribute. Das ist
keine Aussage, dass das System keine Beziehungen besitzt. Der originale Nachweis bleibt
unverändert in GitLab. Alle Parser-/Metadatenlimits: [Spec](../superpowers/specs/2026-11-29-systemanalyse-reconcile-design.md).

## Explizites Binding und reale Feldfreigabe

Die Binding-Vorlage muss anhand eines vorhandenen Assets angepasst werden:

- manifest_sha256: tatsächliche Exportbytes, nicht der YAML-/Review-Digest.
- subject: genau dieselbe Quellenidentität wie im Export.
- target_url: dieselbe HTTPS-API-URL wie die lokale KIX_-Lesekonfiguration.
- asset_id, asset_number, class_id: explizit bestätigte Bestandszuordnung.
- fields: FactKey → tatsächlicher KIX-Definitionspfad; maximal16 eindeutige Zielpfade.

`KIX_ASSET_FIELDS` muss alle gewählten Zielpfade für diese Klasse bereits lesend freigeben.
Keine automatische Erweiterung. Es wird weder nach Namen/IP/MAC gesucht noch aus „kein
Treffer“ eine neue Anlage abgeleitet. Das Binding darf nicht aus untrusted Befundtexten
als bereits bestätigte Zuordnung interpretiert werden.

```sh
# Erst mit eigener, geprüfter lokaler Binding-Datei ausführen.
uv run --frozen kix-cmdb compare .kix-cmdb-intake/export.json \
  --binding .kix-cmdb-intake/binding.json \
  --report .kix-cmdb-intake/comparison.json
```

`compare` ist der einzige neue Netzwerkpfad. Er lädt den vorhandenen Leserzugang erst
nach Digest-/Identitätsprüfung. partial/failed Quelle liefert blocked_source ohne
Konfiguration/Auth/Netzwerk. Fehlendes Feldprofil/API-Mismatch blockiert vor Auth.
Kein Rückgriff auf Writer-/Seed-Zugang oder Schreibschalter.

Vier feste GETs prüfen Assetmetadaten, gebundene Version samt Definition/Data, aktuelle
Klassendefinition und Metadaten erneut. Maximal6 HTTPs einschließlich Auth/Logout, bestehende
Timeouts/Antwortgrenzen. Quelle/Nummer/Klasse, Schema- oder Versionsdrift und HTTP-/Datenfehler
brechen ab; keine automatischen Retries oder „Teil-Erfolge“. Ein altes Schema wird nicht
automatisch migriert. Die doppelte Metadatenprüfung ist keine atomare Snapshot-Garantie.

## Feldzustände und Ausgabe

| Zustand | Bedeutung | Konsequenz |
| --- | --- | --- |
| same | ausgewählter KIX- und Quellwert gleich | keine Änderung nötig |
| fill_candidate | KIX-Wert leer, bekannter Quellwert passend zum Feldtyp | Kandidat zur Prüfung, keine Schreibfreigabe |
| conflict | KIX enthält einen abweichenden Wert | fachlich prüfen; Zeitstempel allein entscheidet nicht |
| unknown | Quelle O/null | aktuellen KIX-Wert erhalten |
| not_provided | gemapptes Feld fehlt im Manifest | aktuellen KIX-Wert erhalten |

Nicht gemappte Facts werden gezählt, nicht exportiert/verglichen. Im Manifest vorhandene
Beziehungen werden als unprocessed_relation_count gemeldet und nicht aufgelöst oder verändert.
Alle bekannten Werte müssen zum tatsächlich gelesenen einfachen Feldtyp passen. Keine
NIC-/Disk-/Softwarekomplexstrukturen, Root-Name-/Statusänderungen oder erforderlichen Daten
aus dem Auditdatum erfinden. Vorhandene technische Feldgrenzen bleiben bestehen.

STDOUT: nur Digests, kontrollierter Status und Zähler; keine Werte, Quellenpfade, Asset-IDs
oder URLs. Optionaler Report enthält ausschließlich gemappte, lokal erlaubte Vorher- und
Quellwerte samt Nachweisen und gebundenen Metadaten. **Vertrauliche lokale Datei**,
keine automatische Geheimniserkennung. O_EXCL/NOFOLLOW/0600 und fsync, kein Überschreiben.
Elternverzeichnis muss existieren; Symlink-Eltern werden geprüft, aber nicht atomar gesperrt.
Bei Dateifehlern kann eine private Teildatei bleiben; nicht blind erneut denselben Pfad verwenden.

review_required bleibt true, ready_for_write bleibt false. freshness_checked=false:
Aktualität und Wahrheit werden nicht unabhängig bestätigt. Exit0 bedeutet gültiger Export
oder kontrollierter Vergleichsbericht, auch blocked_source. Exit2 ist ein kontrollierter
Datei-/Validierungs-/Konfigurations-/KIX-Fehler. Kein Exitcode ist eine Freigabe.

## Verifikationsgrenze und Folgephase

Synthetische Export-/Mock-HTTP-/CLI-Prüfungen belegen Verträge und Fehlergrenzen.
Am 29.11.2026 wurde ein technischer Live-Gesamtfluss am bestehenden synthetischen
Pilotasset bestätigt: 1 same, 1 unknown, 0 Geschäfts-Writes. Die G-Deklaration dieser
Testfixture stammt aus einem vorherigen erlaubten KIX-Leseabruf, nicht aus einem ausgeführten
Systemanalyse-Skill. Das ist kein unabhängiger Fakten-/Identitäts- oder echter Skill-Nachweis.
Das dafür fehlende lokale Leserprofil wurde nach ausdrücklicher Freigabe für genau
SectionGeneral.Model/SectionSoftware.OperatingSystem in Klasse4 ergänzt, ohne KIX-Rollenänderung.
Seit 0.22 verbindet die [Delta-Vorbereitung](cmdb-asset-preview.md) ausdrücklich ausgewählte
Kandidaten mit der vorhandenen Asset-Schreibvorschau. Ausführung bleibt an unabhängige lokale, operationsbezogene Freigabe
gebunden. Audit-/Kali-Adapter, CMDB-Beziehungspflege und FAQ-Publikation bleiben offen.
