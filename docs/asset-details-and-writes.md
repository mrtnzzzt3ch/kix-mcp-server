# Asset-Details, Anlage und gezielte Änderungen (0.11)

0.11 ergänzt die Basisrecherche aus 0.10 um sechs Werkzeuge. Sie lesen klassenspezifische
Details bzw. bereiten genau eine Anlage oder Änderung zur unabhängigen lokalen Freigabe
vor. Die Entwicklung verwendet synthetische Daten und Mocks. Ein gesondert freigegebener Live-Pilot am 28.11.2026 bestätigte eine synthetische Anlage
und eine gezielte Modelländerung; siehe docs/integration-validation.md. Daraus folgt keine
Dauerfreigabe für weitere Schreiboperationen.

## Umfang

- `kix_get_asset_schema(class_id)`: begrenzte Feldbeschreibungen und Definitionsbezug einer
  lokal freigegebenen Klasse. Keine Defaults, DefinitionString oder rohe Definition ausgeben.
- `kix_get_asset_attributes(asset_id)`: nur lokal freigegebene einfache Attribute aus der
  gebundenen letzten Asset-Version, mit Asset-/Versions-/Definitions-ID. Keine Referenzauflösung.
- `kix_prepare_asset(class_id, name, deployment_state_id, incident_state_id, attributes)`:
  Anlagevorschlag anhand der aktuellen Klassendefinition, noch kein Geschäfts-POST.
- `kix_create_asset(plan_id, sha256)`: genau den unabhängig lokal genehmigten Anlageplan ausführen.
- `kix_prepare_asset_update(asset_id, attributes=None, name=None, deployment_state_id=None,
  incident_state_id=None)`: gewünschte Änderungen, gebundener Ausgangszustand und Vorher/Nachher.
- `kix_update_asset(plan_id, sha256)`: genau den unabhängig genehmigten Änderungsplan ausführen.

`attributes` ist eine begrenzte Zuordnung aus vollständigem Definitionspfad zu String bzw.
Stringliste, z. B. SectionGeneral.Vendor oder SectionNetwork.FQDN. Wiederholbare Blätter
werden als vollständige geordnete Liste ersetzt; keine indexbasierten Teiländerungen.
Unterstützt sind Text, TextArea, Date und DateTime unter nicht wiederholten Dummy-Sektionen.
Komplexe Netzwerkinterfaces mit Unterfeldern, Anhänge, Objektverknüpfungen und andere Typen
werden nicht beschrieben. Klasse und Nummer eines bestehenden Assets werden nicht geändert;
Löschung, Bulk-Operationen und automatische Reparaturen sind kein Bestandteil dieser Version.

## Getrennte lokale Feldfreigaben

Lesen verwendet weiter die vorhandene `.env`/KIX_-Lesekonfiguration. Zusätzlich explizite
Feldfreigaben je Klasse; ohne Freigaben bleiben beide neuen Detailwerkzeuge ohne Netzwerk
blockiert. Beispielwerte **nur nach Prüfung der eigenen Klasse/Definition** übernehmen:

```dotenv
KIX_ASSET_FIELDS={"4":["SectionGeneral.Vendor","SectionGeneral.Model","SectionHardware.SerialNumber","SectionNetwork.FQDN","SectionSoftware.OperatingSystem","SectionWarranty.FirstUsageDate"]}
```

Die beim Betreiber gelesene Computer-Klasse hat ID 4 und drei Definitionsversionen. Die
neueste beobachtete Definition hat ID 19 / Version 3. Diese IDs sind keine Produktkonstanten.
FirstUsageDate ist dort ein obligatorisches einfaches Datumsfeld. Herstellerunabhängige
Nutzung erfordert die jeweils tatsächlichen Klassen-IDs und Feldpfade.

Schreiben verwendet getrennt `.env.write`/KIX_WRITE_ und niemals das Lesekonto als Fallback.
Die vorhandene Ticket-Schreibkonfiguration bleibt kompatibel, wird für Asset-Writes aber
nicht um Ticket-Queue-/Artikel-Konfiguration vorausgesetzt. Beispielauszug:

```dotenv
KIX_WRITE_ENABLED=false
KIX_WRITE_ASSET_CREATE_ENABLED=false
KIX_WRITE_ASSET_UPDATE_ENABLED=false
KIX_WRITE_BASE_URL=https://kix-test.example.invalid/api/v1
KIX_WRITE_USERNAME=asset-writer
KIX_WRITE_PASSWORD=
KIX_WRITE_TIMEOUT=15
KIX_WRITE_ASSET_FIELDS={"4":["SectionGeneral.Vendor","SectionGeneral.Model","SectionHardware.SerialNumber","SectionNetwork.FQDN","SectionSoftware.OperatingSystem","SectionWarranty.FirstUsageDate"]}
KIX_WRITE_ASSET_DEPLOYMENT_STATE_IDS=[16]
KIX_WRITE_ASSET_INCIDENT_STATE_IDS=[1]
```

Beispiel-Status-IDs sind installationsbezogen zu verifizieren. Beide Operationen haben einen
eigenen Schalter zusätzlich zum allgemeinen Write-Opt-in; alle bleiben standardmäßig false.
Profil-Schlüssel begrenzen die zugelassenen Klassen, ihre Pfadlisten die veränderbaren
Attribute. Statuslisten begrenzen die vorgeschlagenen neuen Zustände. Maximal 10 Klassen,
20 Pfade pro Klasse, eindeutige Pfade, positive kanonische Klassen-IDs und positive Status-IDs.
Konfiguration lazy laden; Serverstart und server_info bleiben lokal.

## Definition, Pflichtfelder und Datenübernahme

Definitionen als strukturierte JSON-Daten parsen, niemals DefinitionString ausführen.
Die aktuelle Definition wird anhand der höchsten numerischen Version ausgewählt, nicht
anhand der ID oder Listenreihenfolge. Leere, widersprüchliche oder möglicherweise auf 100
Einträge gekürzte Definitionssammlungen blockieren. Maximal 100 Knoten, vier Pfadebenen;
mehrdeutige/ungültige Schlüssel, Kardinalitäten und Eingabetypen werden abgewiesen.

Pflichtwerte, unterstützte Array-Kardinalitäten, Text-MaxLength und ein eigener Grenzwert
von 2000 Zeichen je Wert werden lokal geprüft. Name maximal 128 druckbare Zeichen. Datum
YYYY-MM-DD, DateTime YYYY-MM-DD HH:MM:SS in KIX-Serverzeit ohne angenommene Zeitzone.
TextArea erlaubt Zeilenumbrüche/Tabulatoren, andere unterstützte Typen keine Steuerzeichen.
Nicht unterstützte obligatorische Strukturen, auch wiederholbare Dummy-Sektionen, blockieren
vor POST. Die lokale Prüfung ersetzt nicht sämtliche installierten Backend-/Pluginregeln.

Der Versionsabruf liest Data und die zu dieser Version gehörende Definition. Die KIX-API
liefert dabei mehr Daten, als die Tool-Ausgabe sichtbar macht. Lesen projiziert ausschließlich
die explizit freigegebenen Werte; es gibt keine automatische Geheimniserkennung. Feldfreigaben
sind deshalb bewusst und installationsbezogen zu wählen. Überlange oder nicht unterstützte
Werte führen zu einem bereinigten Fehler, nicht zu stiller Kürzung.

Beim Ändern werden alle vorhandenen unterstützten einfachen Werte erhalten, auch nicht zur
Änderung freigegebene. Nicht ausgewählte Werte bleiben intern bzw. im privaten Plan; sie
erscheinen weder in MCP-Vorschau noch CLI-show. Nicht leere komplexe, unklare oder undefinierte
Daten blockieren eine Änderung; sie werden nicht stillschweigend ausgelassen. Leere optionale
Text-/Listenwerte und leere Dummy-Inhalte werden logisch als abwesend verglichen; technische
Leerrepräsentationen werden nicht bytegenau konserviert. Die Rückprüfung vergleicht dieselbe
normalisierte Beobachtung. Bereits gleiche Werte erzeugen keinen Schreibplan.

Die Definition der vorhandenen Version muss mit der aktuellen Klassendefinition übereinstimmen;
keine implizite Schemamigration. Geplante Änderungen sind an Definition-ID, Schema-Fingerprint,
API-Ziel, Schreibkonto, Feldprofil sowie beim Update an Asset-Metadaten und Hash der gesamten
beobachteten einfachen Daten gebunden. Unsichtbare/verschlüsselte Backendwerte können dadurch
nicht unabhängig bewiesen werden. Kein Snapshot oder atomarer serverseitiger If-Match.

## Unabhängige Freigabe und private Ablage

Nach Erhalt der Vorschau den tatsächlich gespeicherten Plan lokal prüfen und genehmigen:

```sh
uv run --frozen kix-asset-write show --plan-id '<Plan-ID>'
uv run --frozen kix-asset-write approve --plan-id '<Plan-ID>' --sha256 '<SHA-256>'
```

Die separate CLI hält Asset-Pläne getrennt von Ticket-Plänen und gibt nur die ausgewählten
Änderungen, Ziel-/Definitionsbindung und Hashes aus, niemals die vollständige private Data-
Payload. Keine CLI-Anmeldung oder KIX-Verbindung. Der SHA-256 bindet die gesamte private
Payload einschließlich zu erhaltender Werte. Dateisystem-/Shellrechte bleiben eine separate
Vertrauensgrenze; unabhängige menschliche Identität wird nicht kryptografisch bewiesen.

Private Pläne/Freigaben/Quittungen unter `.kix-mcp-writes/assets/`, Verzeichnis 0700,
Dateien 0600, keine Symlinks. Die Ablage ist ignoriert und kann vertrauliche Daten enthalten.
Ganze Versions-Data maximal 16000 kanonisch serialisierte Bytes, private Vorschläge maximal
60000 Bytes. Zusätzlich gilt die bestehende 2-MiB-HTTP-Grenze. Kein Rohdaten-/Secret-Logging.

Vor Ausführung: Plan-/Operationsbindung, Freigabe und Opt-ins prüfen, Zielsperre übernehmen,
Definition und Update-Ausgangsdaten erneut lesen. Danach Frist (15 Minuten), aktuelle
Konfiguration inklusive Schreibkonto und lokale Freigabedatei nochmals prüfen. Änderungen
oder Löschung der Freigabe blockieren den Request. Pending für Plan und Ziel dauerhaft
speichern, erst dann Geschäfts-POST. Keine generische HTTP-/JSON-Schreibschnittstelle.

## Geschäftsrequests und Rückprüfung

Anlage ausschließlich POST /cmdb/configitems mit ConfigItem.ClassID und eingebetteter Version
(Name, DeplStateID, InciStateID, Data). Änderungen ausschließlich POST
/cmdb/configitems/{id}/versions mit ConfigItemVersion und denselben Versionsfeldern.
Nummer vergibt KIX; keine Bilder, Anhänge, fremden Versionen oder Root-PATCH-Argumente.

Rückgabe-IDs müssen positive Integer sein. Anlage erwartet HTTP 201, Versionsoperation
HTTP 200 oder 201: bei reiner Vorfallsstatusänderung kann KIX dieselbe Versions-ID nutzen.
Die Quittung behauptet daher nicht pauschal eine neu erzeugte Version. Metadata-GET und
gezielter Versions-GET prüfen Objektbezug, Klasse, Name, beide aktuellen Status-IDs,
Definition und alle unterstützten erhaltenen/geänderten Werte. Updates müssen dieselbe
Asset-Nummer behalten; zurückgegebene Versions-ID und LastVersionID müssen zusammenpassen.

KIX kann Ereignisse/Jobs auslösen. Bei Anlage kann bereits ein Asset existieren, obwohl die
erste Version fehlschlägt. Ein HTTP-Fehler, Timeout, Speicherfehler oder nicht bestätigter
Rückvergleich ist kein Nachweis unveränderten Zustands. Kein automatischer Retry, Ersatzplan,
Cleanup oder Rücksetzen. Dieselbe normalisierte API-URL wird lokal bei unklarer Anlage für
die ganze betroffene Klasse, bei unklarer Änderung für dieses Asset gesperrt, über Pläne
und Schreibkonten hinweg. Erfolgreich bestätigte Quittung vor Entfernen des Zielmarkers
speichern. Ein Absturz dazwischen kann konservativ weitere manuelle Prüfung verlangen.

Zielsperren gelten nur in derselben lokalen Ablage und für diese Asset-Workflows, nicht
für andere Rechner, Clients oder unabhängige Skripte. Gleichzeitige Änderungen nach GET
bleiben möglich. Weitere Nebenwirkungen und versteckte Backenddaten werden nicht global
geprüft. Keine Nebenwirkungsfreiheit aus einem passenden Rückvergleich ableiten.

Ein bestätigter Wiederholungsaufruf liefert die gespeicherte, an Plan/Operation/Asset
gebundene Quittung mit replayed=true. Ein Integritätshash sichert den gespeicherten Inhalt
gegen versehentliche Veränderungen; er ist kein Schutz gegen den Dateieigentümer. Kein
neuer Login oder Geschäftsrequest und keine Aussage über den heutigen Assetzustand.

## Prüfstatus

Synthetische Mock-/MCP-/CLI-/STDIO-Tests prüfen Pflicht- und Wertgrenzen, rohe Defaults und
nicht ausgewählte Werte, Definitionswechsel, Datenverlustgrenzen, Stale-Targets, abgelaufene/
zurückgezogene Freigaben, getrennte Operationen, HTTP-/Speicherfehler, unklare Ergebnisse,
planübergreifende Sperren, Konkurrenz und Quittungswiederholung. Keine produktiven Tests.
Die Klassenstruktur der Computer-Testklasse wurde zuvor lesend untersucht. Schema- und
Attributwerkzeug sind anschließend am synthetischen Testasset über STDIO rein lesend
bestätigt, mit nur pro Kindprozess gesetztem Feldprofil und ohne Protokollierung der Werte.
Der Versionsabruf liefert die Parent-ConfigItemID als kanonische Dezimalzeichenfolge;
diese wird streng an die angefragte ID gebunden, bool/andere/mehrdeutige IDs werden verworfen.
Die Schreibwerkzeuge sind noch nicht live bestätigt. Rechte müssen am separaten Schreibkonto
geprüft werden, ohne Admin-Fallback oder automatische Rollenerweiterung. Jede Live-Anlage und
-Änderung benötigt einen konkret benannten Zielumfang und eigene Freigabe.

## Ergänzung0.33

[Einzelne GeneralCatalog-Auswahlfelder](asset-catalog-selections.md) ergänzen die zuvor
rein text-/datumsbezogenen Verträge mit separaten Freigaben und optionalem choice_guard.
Historische Textpläne und ihre Digests bleiben erhalten.
