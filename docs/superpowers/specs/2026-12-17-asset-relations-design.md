# E1: bestehende Asset–Asset-Verknüpfungen lesen

Entwurf vom 17.12.2026 (Abendlauf, Roadmap E). Erster kleiner Schritt; keine Linktypen-
Auflösung, keine Schreibwege (F), keine Referenzattribute (D). Belege:
[API-Analyse E1](../../development/kix-api-analysis.md#e1--assetasset-verknüpfungen-lesen-entwurf-17122026).

## Umfang

- Neues Funktionsmodul `asset_links` mit genau einem Werkzeug
  `kix_list_asset_relations(asset_id, limit=10, offset=0)`.
- **Standardmäßig abgeschaltet:** nicht in `DEFAULT_MODULES`, nicht in Desktop-/Writer-
  Paketen. Aktivierung nur über `KIX_MCP_MODULES` bzw. explizite Python-Auswahl. Bestehende
  Default-Werkzeugzahl (47) und Paketumfänge bleiben unverändert.
- Ablauf wie 0.14: Quellasset GET /cmdb/configitems/{id} (nur ConfigItemID/Number/Name),
  dann GET /links mit fester Suche Object=ConfigItem AND ObjectID=<id> und API-Filter
  SourceObject EQ ConfigItem AND TargetObject EQ ConfigItem, Sortierung Link.ID:numeric,
  danach je Gegenstelle eigener Asset-GET. Peer-Cache nur innerhalb der Seite.
- limit 1..20, offset >= 0, höchstens 22 GETs plus eigene Auth/Logout.
- Ausgabe: bestehendes LinkPage-Modell. `direction` incoming/outgoing beschreibt nur
  technische Quelle/Ziel des Datensatzes; `link_type` unveränderter Backendname.

## Strenge Prüfung

- Nur ConfigItem/ConfigItem-Paare, gebunden an das Quellasset; Selbstverknüpfungen,
  doppelte/unsortierte/zu große Seiten, nicht kanonische IDs und Typnamen > 256 Zeichen
  abweisen, bevor Gegenstellen gelesen werden.
- Quelle oder /links 401/403/404/sonstig: abbrechen. Gegenstelle 403/404: `unavailable` mit
  ID; 401/andere Fehler: kein Teilerfolg.

## Bewusst ausgeschlossen

- GET /links/types und Type als Suchfeld: belegter `TypeLookup`-INSERT bei fehlenden Typen.
  Fachliche Richtungsnamen (SourceName/TargetName/Pointed) erst in E2 mit eigenem Gate und
  Betreiberprüfung.
- Rekursion/Graphen, Abhängigkeitsdeutung, Includes, Asset-Data, Versionen, Link-Writes.

## Gegenargumente und Risiken (Advocatus Diaboli)

- *Neue GET-Nebenwirkung:* LinkSearch kann über `ObjectLookup` einen fehlenden
  `link_object`-Eintrag anlegen. Das gilt bereits für 0.14 und wurde dort nicht
  dokumentiert. Deshalb Opt-in-Modul statt Default; keine Behauptung globaler Schreibfreiheit.
- *Ohne Typsemantik geringer Nutzen?* Typname plus technische Richtung reicht für
  Nachschlagen, nicht für Abhängigkeitsanalysen. Das wird ausdrücklich so beschrieben,
  statt Richtungsnamen aus Typnamen zu raten.
- *Opt-in statt Gate-Variable:* Ein Modul außerhalb des Defaults ist im Desktop-Paket
  nicht erreichbar. Gewählt, weil es Paketumfang und Dialog nicht verändert; ein späteres
  Paketfeld wäre eine eigene Entscheidung.
- *Filter-AND nicht live geprüft:* Bei abweichender Serverlogik weist die Client-Paarprüfung
  fremde Datensätze ab, statt sie anzuzeigen.
