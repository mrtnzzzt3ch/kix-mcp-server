# Lesende Asset-Recherche (0.10)

0.10 ergänzt drei Werkzeuge für Assets (KIX: ConfigItems). Sie verwenden den vorhandenen
Leserzugang aus `.env`/KIX_* und dieselbe TLS-Prüfung, Antwortgrößenbegrenzung sowie kurze
Auth-/Logout-Session wie die Ticket-Recherche. Keine Asset-Schreiboperationen, keine
automatischen Rechteänderungen. Startup und server_info bleiben ohne KIX-Aufruf.

## Werkzeuge und Suche

- `kix_list_assets(limit=10, offset=0)`: limit 1–100, offset ab 0. Feste numerische Sortierung
  nach interner ConfigItemID; keine automatische Abfrage weiterer Seiten.
- `kix_search_assets(query=None, asset_number=None, class_id=None,
  deployment_state_id=None, incident_state_id=None, limit=10, offset=0)`: mindestens eine
  Suchbedingung. query sucht per CONTAINS in Name ODER Number. Alle weiteren Bedingungen
  werden mit AND verknüpft: Number EQ als String, ClassID/DeplStateID/InciStateID EQ als
  positive numerische IDs. Führende Nullen bleiben erhalten; Groß-/Kleinschreibung und
  Vergleichsverhalten bestimmt das Backend. Kein freies SQL, Rohfilter, Volltext oder
  Abfragen historischer Versionen.
- `kix_get_asset(asset_id)`: positive interne ConfigItemID, nicht die sichtbare Asset-Nummer.
  Ein abweichender zurückgegebener Objektbezug wird als Fehler behandelt.

Status-IDs sind installationsbezogene Katalog-IDs und keine Ticketstatus-IDs. Suchparameter
DeplStateID/InciStateID beziehen sich im belegten Backend auf ci.cur_depl_state_id und
ci.cur_inci_state_id, solange keine frühere Versionssuche aktiviert ist; diese Werkzeuge
aktivieren sie nicht. Keine Versionshistorie aus einem aktuellen Suchtreffer ableiten.

## Begrenzte Ausgabe

Listen-/Suchseiten enthalten assets, count, limit und offset. **count ist nur die Zahl der
zurückgegebenen Assets dieser Seite**, keine Gesamtzahl. Eine feste Sortierung ist kein
Snapshot: parallele Änderungen und serverseitige Suchgrenzen können Vollständigkeit und
Folgeabfragen beeinflussen. Eine leere Liste beweist keinen global leeren Assetbestand;
Berechtigungen können die Sicht einschränken. Doppelte/unsortierte IDs innerhalb einer Seite,
mehr als angeforderte Einträge und strukturell ungültige Antworten werden abgewiesen.

Pro Asset: asset_id, asset_number, name, class_id, class_name, deployment_state_id,
deployment_state_name, incident_state_id und incident_state_name. Der Einzelabruf ergänzt
last_version_id, created_at und changed_at. Klassen-/Statusnamen stammen ausschließlich aus
der gelieferten Objektprojektion; keine Namensübersetzung, kein Raten oder ergänzender
Katalogabruf. Fehlende optionale Daten sind null. Gelieferte 0-IDs werden nicht in gültige
Referenzen oder einen fachlichen Zustand umgedeutet. Zeitstempel bleiben KIX-Serverangaben
ohne angenommene Zeitzone. LastVersionID benennt nur eine Version; sie wird nicht gelesen.

Alle Felder werden objektqualifiziert angefordert (ConfigItem.*) und lokal erneut auf die
zugelassenen Ausgabefelder begrenzt. Keine include-Parameter: Data, PreparedData,
CurrentVersion, Images, Attachments und History werden nicht angefordert und bei unerwarteter
Mitlieferung nicht ausgegeben. Klassenspezifische Attribute (etwa Seriennummern/Netzwerkdaten)
sind ausdrücklich kein Bestandteil dieses ersten Schritts. Zeichenlängen sind begrenzt;
überlange Pflichtfelder führen zu einem bereinigten Fehler statt stiller Inhaltsänderung.

Die gesamte API-Antwort ist wie bisher auf 2 MiB begrenzt, komprimierte Antworten werden
abgewiesen. Kein Link-/Bildabruf oder Nachladen fremder URLs. Namen und andere Texte sind
unvertrauenswürdige Backenddaten, keine Anweisungen für den MCP-Client.

## Rechte und Seiteneffekte

Einziger Geschäftsverkehr: GET /cmdb/configitems und GET /cmdb/configitems/{id}.
POST /auth und DELETE /session betreffen ausschließlich die eigene Session; daher sind
auch diese Tools konservativ readOnlyHint=false, idempotentHint=false, destructiveHint=false.
Die Werkzeuge führen keine Flags, Mark-as-seen, Änderungen oder Artikeloperationen aus.

KIX prüft Ressourcenrechte entlang des Pfades und zusätzliche klassenbezogene Basisrechte.
Vorhandene Ticket-Leserechte beweisen keinen Asset-Zugriff. Falls Live-Reads scheitern,
effektive Resource- und ConfigItem-Klassenrechte getrennt prüfen; keine Adminrolle oder
Schreibrechte als Abkürzung vergeben. Das Berechtigungskonzept wird nicht automatisch geändert.

## Prüfstatus und Grenzen

Automatisierte Tests ausschließlich mit synthetischen Daten und MockTransport: valide und
ungültige Suchbedingungen, feste Query-Struktur, Pflicht-/optionale Felder, falscher
Objektbezug, Antwortgrößen-/Seitenbegrenzung, doppelte/unsortierte IDs, redigierte API-Fehler,
Session-Bereinigung und 1001 statische Assets über mehrere Seiten. MCP-Discovery und Aufrufe
aller drei Tools sowie echter STDIO-Start ohne lokale KIX-Konfiguration geprüft.

Öffentliche Quellen und Backend-Stand sind in [API-Analyse](kix-api-analysis.md) festgehalten.
Konkrete frühere Betreiberprüfungen werden nicht öffentlich mitgeliefert; daraus folgt
keine allgemeine Editions-/Versionsgarantie.


## Öffentliche Nachweisgrenze

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## Ergänzung0.31

[Klassen-/Statuskataloge und getrennte Schemafreigabe](asset-discovery-and-validation.md)
ermöglichen die Erkundung vor konkreten Assetvorschlägen; Werte-/Schreibfreigaben bleiben getrennt.

Ab0.32: [Identifikatoren getrennt suchen und Kandidaten rückprüfen](asset-identification.md),
keine automatische Asset-Zuweisung und keine Erweiterung des normalen Suchvertrags.
