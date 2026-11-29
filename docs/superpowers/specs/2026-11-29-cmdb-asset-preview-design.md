# CMDB-Delta → vorhandene Asset-Vorschau 0.22

KIX bleibt CMDB. Ein neuer CLI-Befehl erzeugt ausschließlich einen privaten, noch nicht
genehmigten update_asset-Plan aus ausgewählten, frisch geprüften Deltas. Keine Ausführung,
Schalteraktivierung, neue Asset-/KIX-Schreibroute oder automatische Anlage.

## Auswahl und frischer Reader-Abgleich

`kix-cmdb prepare-update MANIFEST --binding BINDING --selection SELECTION.json`.
Selection enthält selection_version=1, manifest_sha256, binding_sha256,
comparison_sha256, writer_login und decisions: FactKey → fill|replace_conflict (1–16).
comparison_sha256 ist der SHA-256 der deterministisch serialisierten privaten Reportbytes
aus compare --report. Keine Geschäfts-Schreibfreigabe: diese folgt unabhängig über
kix-asset-write show/approve und vorhandene Plan-ID/SHA-256.

Manifest/Binding/Selection streng und auf exakte Digests/Subject prüfen, Quelle complete.
Vor Netzwerk Writer-Opt-ins/Account/API-Ziel/Klasse und ausgewählte Writer-Feldprofile prüfen;
kein Fallback, keine Aktivierung. Danach vorhandenes compare_manifest frisch ausführen.
Der private Vergleich enthält zusätzlich Hashes aller gelesenen Assetmetadaten und der
internen Version-Data, ohne zusätzliche Rohwerte in der öffentlichen Summary.

Frischen Reportdigest exakt mit Selection vergleichen. Nur fill_candidate mit fill und
conflict mit replace_conflict akzeptieren. Same/Unknown/NotProvided, nicht gemappte oder
unbekannte Auswahl blockieren. Keine implizite Übernahme aller Konflikte. Keine Änderungen
von Root-Name, Klasse/Nummer, Status, Beziehungen oder unselektierten Feldern.

## Writer-Vorbereitung

Vorhandenes asset_ops.prepare_update wiederverwenden; nur interne optionale Argumente
intake und expected_snapshot ergänzen, keine neuen MCP-Argumente. Beide müssen gemeinsam
vorliegen. Guard bindet API-Ziel, Writer-Login, Asset-ID/Nummer/Klasse/Versions-ID,
Definition-ID/-Fingerprint, Metadatenhash und rohen Version-Data-Hash des frischen Readers.

Writer-Konfiguration unmittelbar vor seinem Netzwerkzugriff erneut prüfen; zu Guard
passend und ausgewählte Pfade freigegeben. Unter vorhandenem lokalem Target-/Pending-Guard
Asset, Version, Schema lesen und Metadaten erneut prüfen. Root-/Data-/Schema-Drift gegen
Reader-Snapshot vor Persistenz blockiert. Frische Writer-Konfiguration nach Netzwerk muss
weiter identisch sein. Keine atomare oder verteilte Snapshot-/Sperrgarantie behaupten.

Provenienz als optionales intake-Feld im AssetProposal: vier Input-/Reviewdigests,
Source/Subject, ausgewählte Feldzuordnungen und Evidence. Keine unselektierten Quelldaten.
Nur update_asset, vollständige Source, ausschließlich G/A. Das Feld wird bei None aus der
Serialisierung ausgeschlossen: historische Proposal-Digests ohne dieses Feld unverändert.
Bei Intake alle Änderungen exakt auf ausgewählte Attribute beschränken, keine Root-Updates.
Modellvalidierung bindet angezeigte Nachherwerte an Payload und erhält Root-Metadaten;
Execute vergleicht tatsächliche Vorherwerte und sämtliche Payload-Differenzen erneut mit
der Auswahl, damit auch neu genehmigte manipulierte Pläne keine versteckten Änderungen tragen.

Plan-Payload, Quellenprovenienz und Vorherzustand unterliegen gemeinsam bestehendem Digest,
15-Minuten-TTL, Writer-/Ziel-/Profilbindung und unabhängiger Approval. Änderungen an der
Provenienz nach Approval müssen Digestprüfung scheitern lassen. Bestehende execute_asset-
Pending-/Readback-/Replay-Regeln bleiben unverändert, keine Wiederholungen bei Unsicherheit.

Die Ausführung nutzt den genehmigten Quell-Snapshot im Plan; Quelldateien werden dabei
nicht erneut geöffnet. Neue Sourcebytes verlangen neuen Abgleich/Auswahl/Plan. Die Frische
des Producer-Befunds und seine Wahrheit bleiben fachlich zu prüfen, nicht automatisch bestätigt.
Neue identische Vorbereitungen sind nicht als verteilte Idempotenz garantiert.

## Ausgabe, Grenzen und Abnahme

CLI nur status=prepared, plan_id, sha256, expires_at, field_count, approval_required=true,
ready_for_write=false. Ausgewählte Werte/Evidence über lokalen show-Befehl prüfen.
Kein apply-/approve-Befehl in kix-cmdb. Writer-Schalter bleiben standardmäßig deaktiviert.

Tests mit MockTransport: vollständige Bridge inkl. lokalem show/approve und exakt einem
synthetischen POST/Readback/Replay; aktuelle/fehlende Auswahl, Source-/Ziel-/Writer-/Profil-
Fehler vor Auth, Reader→Writer-Drift, Pending/Expiry/Provenienztamper und alte Wire-Digests.
Realer Vorbereitungsnachweis nur bei vorhandenen Opt-ins und verifizierter Zuordnung;
keine Live-Änderung aus dem Entwicklungsauftrag ableiten. Vollständige Checks, Review,
Release/CI-Nachweis. Neue KIX-API-Belege sind nicht nötig: keine neue Route oder Payloadart.
