# Quellenneutrale Erweiterung und Legacy-Migration0.24

Der Server stellt KIX-Fähigkeiten bereit. Externe Programme wählen ihre Datenquellen,
Formate, Nachweisablagen und fachlichen Abgleichstrategien selbst. Es gibt keine allgemeine
Liste unterstützter Producer oder Vorgabe zugunsten eines Skill-/Monitoring-/ERP-Produkts.

## Allgemeiner Assetpfad

Normale MCP-Assetwerkzeuge behalten ihre Argumente und benötigen keine Herkunftsstruktur.
Für Python-Erweiterungen bietet die bestehende interne prepare_update-Funktion zusätzlich
optional ChangeProvenance plus AssetPreparationGuard. Das ist ein geprüfter interner
Erweiterungspunkt, kein zugesichertes öffentliches Plugin-SDK und **kein neues MCP-Argument**.
Eine beliebige Schnittstellenänderung außerhalb des dokumentierten internen Vertrags ist
nicht durch die Quellenneutralität erlaubt; lokale Profile und KIX-Validierung gelten weiter.

Neutrale Provenienz enthält:

- source: frei benannter producer-Identifier, reference/revision, observed_at mit Offset,
  run_status=complete als Deklaration;
- subject: namespace/key als explizite Quellidentität, keine automatische Assetzuordnung;
- selected_fields: 1–16 frei benannte Identifier auf tatsächlich erlaubte KIX-Attributpfade;
- evidence: identische Schlüssel mit method, reference und observed_at je ausgewähltem Feld.

Namen/Methoden sind begrenzt, Quellen-/Nachweisreferenzen maximal2048 Zeichen. Zeitangaben
belegen keine Wahrheit oder Frische. Weder URLs noch Dateien werden anhand einer Referenz
abgerufen. G/A/O, CI-YAML, GitLab und herstellerspezifische Fact-Schlüssel sind im neutralen
Modell nicht vorgeschrieben. Nachweise sind untrusted data und können sensible Daten
enthalten; keine automatische Geheimnis- oder Wahrheitsprüfung.

Die Vorbereitung verlangt einen gebundenen Asset-Snapshot und prüft Writer/Ziel/Profil,
Metadaten/Data/Schema frisch. Sie darf nur die ausgewählten Attribute ändern. Herkunft,
Payload und Vorherzustand sind im Plan-Digest gebunden; Show zeigt die Herkunft privat an.
Unabhängige lokale Approval,15-Minuten-TTL, Pending vor POST, Rückprüfung und historische
Quittung bleiben unverändert. Nachträgliche Herkunftsänderung, verdeckte Felder oder Root-
Änderungen blockieren. Herkunft wird niemals als neues Feld an KIX geschickt.
Keine atomare Snapshot-/verteilte Sperr- oder globale Nebenwirkungsfreiheit behauptet.

## Alte Manifeste und Pläne

Intake-Format1 aus0.20–0.23 bleibt ausdrücklich **Legacy**. Seine Producerliste,16 Fact-
Schlüssel und G/A/O-Regeln bleiben unverändert validiert, damit ältere Manifeste nicht
still anders interpretiert werden. models/cmdb_intake.py und models/cmdb_plans.py reexportieren
Kompatibilitätsmodelle; allgemeine Writer importieren diese Importkette nicht mehr.

Alte AssetProposal.intake-Daten bleiben byte-/digestkompatibel; zusätzliches provenance=None
wird nicht serialisiert. Beide Provenienzformen zugleich sind verboten. Pläne, Approvals,
Pending und Quittungen werden weder migriert noch automatisch neu genehmigt. Im Zweifel
blockiert ein bestehender unklarer Ausgang weitere Writes wie bisher. Keine Ersatzpläne als Retry.

JSON inspect/compare/prepare-update bleiben bestehende Legacy-CLI, kein universeller Import
für Kontakte/ERP oder beliebige Fremdformate. Die neutrale Produktfähigkeit ist die KIX-
Assetoperation mit ihren Schutzgrenzen; ein externes Mapping ist separat verantwortlich.

## Separat installierbarer YAML-Beispieladapter

Der historische Systemanalyse-YAML-Konverter liegt jetzt als eigenes Paket
kix-systemanalyse-adapter0.1.4 unter examples/systemanalyse-adapter. Er ist ein extrahiertes
Kompatibilitätsbeispiel, keine Implementierung oder Integration der fremden Skills.
Das normale Serverwheel und dessen sdist enthalten keinen Adaptercode. Der kleine
cmdb_export-Shim lädt nur das ausdrücklich installierte feste Zusatzpaket; ohne dieses
scheitert export-systemanalyse kontrolliert mit Exit2/Installationshinweis. Keine automatische
Installation, Ersatzkonvertierung oder KIX-Anfrage. JSON und MCP funktionieren ohne Zusatz.

Für normalen Betrieb aus dem Checkout:

```sh
uv sync --locked --no-dev
uv run --frozen --no-dev kix-mcp-server
```

Für Entwicklung und Regressionstests installiert `uv sync --locked` die Dev-Gruppe einschließlich
des separat paketierten Beispiels. uv-Workspace/Dev-Abhängigkeit ist nur die gemeinsame
Testverwaltung im bestehenden Repository, keine Core-Laufzeitabhängigkeit. Grundlage:
[uv-Workspace-Dokumentation](https://docs.astral.sh/uv/concepts/projects/workspaces/).

Die beiden Pakete separat bauen:

```sh
uv build
uv build --package kix-systemanalyse-adapter
```

In einer bestehenden Core-Umgebung den kompatiblen Adapter ausdrücklich installieren:

```sh
uv pip install --python .venv/bin/python dist/kix_systemanalyse_adapter-0.1.4-py3-none-any.whl
.venv/bin/kix-cmdb export-systemanalyse --help
```

Der Adapter0.1.4 benötigt Host0.24–0.28 und PyYAML; ältere Adapter behalten ihre Hostgrenzen. Ein anschließendes `uv sync --no-dev` entfernt den
Zusatz wieder; ein normales `uv run` kann die Dev-Gruppe erneut installieren. Für kontrollierte
Laufzeitwahl die passenden --no-dev-Optionen oder direkt die installierten Programme verwenden.
Eigene externe Anwendungen sollen den YAML-Konverter nicht als allgemeinen Importvertrag nutzen.

PyYAML ist keine direkte Serverabhängigkeit mehr, bleibt derzeit aber transitiv über FastMCP
möglich. Die Ausgliederung beweist keine YAML-freie Umgebung oder gemessene Laufzeitverbesserung.

## Verifikation und folgende Etappen

Corewheel ohne Beispiel separat installiert; Server/JSON-Import und kontrollierte Export-
Ablehnung geprüft. CI prüft Corewheel/sdist und getrenntes Adapterwheel sowie Runtime ohne
Dev-Gruppe. Frühere YAML-Angriffstests laufen weiter gegen das separat installierte Paket;
Coverage zählt Core und Beispiel getrennt im gemeinsamen Bericht. Alte Provenienz-Digests
sind eingefroren; neutraler Mockablauf verwendet genau einen Geschäfts-POST plus Rückprüfung
und Replay. Keine Live-Verbindung oder Geschäftsänderung aus dieser Entwicklung.

Funktionsauswahl, Kundenkontexte und bequemere Installation bleiben nachfolgende Etappen;
kein HTTP-Konnektor oder bestehender Kunden-Isolationsnachweis wird daraus abgeleitet.
