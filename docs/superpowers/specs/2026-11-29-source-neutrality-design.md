# Quellenneutralität und separater Beispieladapter0.24

Nutzer hat Fortsetzung der Modularisierung freigegeben. Architekturarbeit nach vereinbarter
Reihenfolge; Routine-Entwurfsfreigabeschleifen entfallen gemäß Autonomie. Keine neue KIX-
Operation, keine Live-Verbindung, keine neue Tool-Signatur, keine öffentliche HTTP-Exposition.

## Produktkern

Allgemeine Asset-Provenienz darf weder cmdb-CLI, CI-YAML noch Producerenum importieren.
Neutrale AssetPreparationGuard und Pfad-/Digesttypen in models/asset_guards.py.
Neues optionales ChangeProvenance in models/provenance.py: producer als begrenzter Identifier,
reference/revision/observed_at (Offset), vollständiger run_status; Subject namespace/key;
selected_fields und evidence mit identischen frei benennbaren Identifier-Schlüsseln (1–16),
eindeutigen belegten Assetpfaden und strukturierten Nachweisen method/reference/observed_at.
Keine zentrale Quellenliste, G/A/O-Pflicht oder automatische Vertrauens-/Frischebehauptung.
Optionales AssetProposal.provenance wird bei None nicht serialisiert; intake und provenance
gegenseitig ausgeschlossen. Allgemeine MCP-Aufrufe benötigen weiterhin keine Provenienz.

prepare_update erhält intern optional provenance zusätzlich zu bestehendem intake; genau
höchstens eines, mit Snapshotguard gemeinsam. Dieselben Writer-/Target-/Scope-/Schema-/
Data-/Metadaten-/TTL-/Approval-/Pending-/Readback-Prüfungen für beide Typen. Auswahl/angezeigte
Änderungen müssen tatsächliche Änderungen exakt beschränken; keine Root-Änderungen.
Provenienz bleibt lokal im Plan-Digest/Show; keine neuen API-Payloadfelder oder MCP-Parameter.
Dieser interne Python-Erweiterungspunkt ist kein stabil versioniertes Fremdplugin-Framework.

## Alte Pläne und Verträge

Vorhandene Intake-Provenienz als explizites Legacy-Modell erhalten; dessen Wirefelder,
Validierung, G/A/O und Producerenum unverändert. Alte models/cmdb_* Imports als Reexports,
keine automatische Umwandlung/Neusignierung von Plänen, Approvals oder Pending. Legacy-
Validatoren liegen unter models/legacy_*.py; sie sind Kompatibilität, keine Produktquellenliste.
Neue generische Provenienz ist eine alternative optionale Struktur, kein Freigabeweg.
Hashes vor Umsetzung für Legacy-Proposal mit intake einfrieren, vorhandenen Pre-intake-Hash
weiter prüfen. Versions0.20–0.23-Manifeste bleiben Legacy-Format1.

## Adapter und JSON-Basis

JSON parse_model aus YAML-Modul in cmdb_contracts.py lösen; compare/prepare importieren nur
diese neutrale Parsefunktion. cmdb_export bleibt kleiner lazy Kompatibilitätsaufruf.
Implementierung nach examples/systemanalyse-adapter/src/kix_systemanalyse_adapter/adapter.py
verschieben, als eigenes optionales Beispielpaket0.1.0 mit PyYAML-Abhängigkeit. Reguläres
Corewheel enthält weder Adaptercode noch YAML-Parser, keine direkte Core-PyYAML-Abhängigkeit.
uv-Workspace/Dev-Gruppe installiert Beispiel für Regressionstests; --no-dev nur Server.
Adapterabhängigkeit auf passenden Host0.24 deklarieren. Kein neues Git-Repository/Release-
Projekt und keine Implementierung der fremden Skills. Beispiel ist extrahierte Kompatibilität.
Ohne Zusatzpaket export-systemanalyse kontrollierter Exit2/Installationshinweis, keine
automatische Installation, keine KIX-Verbindung. inspect/compare/prepare JSON weiter nutzbar.
PyYAML bleibt über FastMCP transitiv möglich; keine YAML-frei-/Performancebehauptung.

## Abnahme

Architekturtests: allgemeine Writer-/Assetmodelle ohne cmdb-/Adapterimporte, Serverprozess
und JSON-Pfade ohne Zusatzpaket/geladenen YAML-Adapter. Neutrale Provenienz synthetisch
unbekannte Producer/Schlüssel plus Fehlergrenzen, genau1 MockPOST, fehlende Approval,
Scope-/Provenienztamper/TTL/Pending/Replay. LegacyWire-SHA gleich. Alle früheren Adapter-
Negativtests weiter gegen separat installiertes Beispiel; dessen Coverage zusätzlich100%.
Buildprüfung Corewheel-METADATA/Inhalte und getrenntes Adapterwheel, Installation ohne
Zusatzpaket im isolierten Testpfad, locked Sync, Ruff, volle Coverage, unabhängiges Review,
Tag/main-Push und CI inkl. Ergebnisnachtrag. Weitere Funktionsprofile/Kundenkontexte/MCPB
bleiben folgende eigenständige Etappen.
