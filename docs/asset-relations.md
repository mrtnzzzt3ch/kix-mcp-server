# Asset–Asset-Verknüpfungen lesen (E1, Entwurf)

Ein lesendes MCP-Werkzeug löst vorhandene Linkdatensätze zwischen zwei Assets
(KIX-Objektname `ConfigItem`) auf. Keine Anlage, Änderung oder Löschung von Links und
keine Auswertung von Referenzattributen in Klassendefinitionen.

- `kix_list_asset_relations(asset_id, limit=10, offset=0)`

## Standardmäßig abgeschaltet

Das Werkzeug gehört zum Modul `asset_links`. Es ist **nicht** Teil der Standardauswahl
und auch nicht der Desktop- oder Writer-Pakete. Es erscheint nur bei ausdrücklicher Auswahl:

```sh
KIX_MCP_MODULES='["assets","asset_links"]' uv run --frozen --no-dev kix-mcp-server
```

Grund: Die von 0.14 bekannte Linksuche kann im belegten Backend einen fehlenden
Objektnamen in `link_object` anlegen (siehe
[API-Analyse](kix-api-analysis.md#e1--assetasset-verknüpfungen-lesen-entwurf-17122026)).
Ob das in einer Installation vorkommt, ist nicht live geprüft. Die Modulauswahl ist die
bewusste Aktivierungsentscheidung; sie ist keine Rechte- oder Mandantengrenze.

## Ablauf und Ausgabe

1. Ausgangsasset lesen (nur ID, Nummer, Name) und ID binden.
2. GET /links mit fester Suche Object=ConfigItem/ObjectID und API-Filter
   SourceObject=ConfigItem UND TargetObject=ConfigItem, Sortierung Link.ID.
3. Je Gegenstelle eigener Asset-GET. 403/404 ergibt `status=unavailable` mit ID;
   401 und andere Fehler brechen ab.

`direction=outgoing` bedeutet: Ausgangsasset steht im Source-Feld des Datensatzes,
`incoming`: im Target-Feld. Das ist keine fachliche Abhängigkeit. Der Typname wird
unverändert ausgegeben; Richtungsnamen (z. B. Parent/Child) werden nicht nachgeladen,
weil GET /links/types im Backend fehlende Typen anlegen kann. Das bleibt einem eigenen
Schritt E2 vorbehalten.

## Grenzen

`limit` 1–20, `offset` >= 0, höchstens 22 GETs plus eigene Anmeldung/Abmeldung.
`count` zählt Linkdatensätze dieser Seite, keine eindeutigen Assets und keine Gesamtzahl.
Selbstverknüpfungen, fremde Objektpaare, doppelte oder unsortierte Seiten werden
abgewiesen. Keine Rekursion, kein Graph, keine Momentaufnahme oder Vollständigkeitsgarantie.
Nachweis bisher durch synthetische Tests und Quellenanalyse.

## Live-Stand (17.12.2026)

Über einen echten STDIO-Prozess live bestätigt: Modul-Gating (mit `asset_links` gelistet,
ohne Modul nicht gelistet und „Unknown tool“) sowie die Argumentprüfung ohne Netzwerk
(limit=0, limit=21, offset=-1, asset_id=0 abgewiesen).

**Nicht live geprüft** sind die eigentliche Linkauflösung (direction, link_type, Status der
Gegenstelle), vorhandene Asset–Asset-Links auf dem Testsystem, die serverseitige Wirkung des
SourceObject/TargetObject-Filters, offset > 0, der 404-Pfad und eine mögliche
`link_object`-Nebenwirkung. Blocker: Proxy-Pflicht der Test-VM bei `trust_env=False` und
HTTP 401 mit veralteter lokaler Leserkonfiguration. Details im
[Integrationsnachweis](integration-validation.md#live-test-auf-dem-betreiber-testsystem-17122026).
