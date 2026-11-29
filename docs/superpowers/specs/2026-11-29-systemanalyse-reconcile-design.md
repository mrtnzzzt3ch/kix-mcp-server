# Systemanalyse-Export und lesender Asset-Abgleich 0.21

KIX führt die CMDB; GitLab bleibt Nachweisablage. Dieser Schritt verbindet den
Systemanalyse-YAML-Entwurf mit Vertrag 1 und einem **rein lesenden**, explizit gebundenen
Bestandsabgleich. Keine Asset-Anlage/-Änderung, Planfreigabe oder automatische Ersatzanlage.
Audit-/Kali-Adapter und Asset–Asset-/FAQ-/Ticket-Writes bleiben getrennte Folgeschritte.

## Export

`kix-cmdb export-systemanalyse SOURCE.yml --review REVIEW.json --output EXPORT.json`.
Review ist lokal, keine MCP- oder KIX-Freigabe. Sie enthält review_version=1,
source_sha256, source (Vertrag-1-Source, kind=systemanalyse), subject und field_map
(FactKey → ci.name oder ci.attribute.<key> usw.) sowie evidence (FactKey → Evidence).
Maximal 16 Fact-Zuordnungen, eindeutige Quellpfade. subject.key muss ci.slug entsprechen.

YAML nur schema=1 und ci-Mapping mit slug; optionale beziehungen-Liste max100. Andere
fachliche Abschnitte bleiben Nachweise, keine implizite Übernahme. Explizit ausgewählte
Pfade dürfen höchstens drei alphanumerische/Unterstrich-Schlüssel enthalten und beginnen
mit ci. Unmapped Daten werden nicht kopiert; gemeldete Anzahl zurückgestellter Beziehungen
ist kein Nachweis fehlender Beziehungen. Export setzt relations=[]; kein KIX-Linkmapping.

Nur UTF-8, <=1 MiB, ein Dokument, <=2000 YAML-Events und <=12 Container-Ebenen.
SafeLoader mit doppelten/nichttextuellen Mappingkeys, Mergekeys, Tags, Ankern und Aliasen
abgewiesen. Keine Python-Konstruktoren/eval oder externen Abrufe. PyYAML explizit deklarieren.

Ausgewählte Felder sind Skalare oder {wert,nachweis}. O/null/leerer Wert wird O/null;
keine Löschabsicht. G/A/O-Marke im Freitext höchstens klassifizieren, keine Quelle/Zeit
daraus erraten. G/A benötigt explizite strukturierte Review-Evidence; abweichende bekannte
Marke blockiert, ebenso bekannte Werte mit O-Review. Bei nackten Werten ist G/A-Review
eine neue explizite Herkunftsdeklaration. Originalnachweis wird dadurch nicht unabhängig bestätigt.
Unbekannte Werte dürfen durch den Review nicht zu bekannten Werten aufgewertet werden.

Review-Digestbindung zuerst prüfen, dann vorhandene Pfade und Werte. Kein stilles Auslassen
ausgewählter Felder. Source.run_status/observed_at/reference bleiben Review-Angaben;
Source.revision wird ausdrücklich `sha256:<Digest der YAML-Datei>` (kein behaupteter Git-SHA).
Vollständigen exportierten Vertrag erneut validieren. Fehler redigieren, keine Teil-Exporte.

Export immutable mit O_EXCL/NOFOLLOW und 0600; Elternverzeichnis muss existieren,
Symlink-Eltern abweisen (keine atomare Auflösungsgarantie). fsync der Datei. Kein Überschreiben,
keine automatische Bereinigung bei unklarem Dateifehler. STDOUT nur Digests/Zähler/Status.

## Asset-Abgleich

`kix-cmdb compare EXPORT.json --binding BINDING.json [--report REPORT.json]`.
Binding: binding_version=1, manifest_sha256, subject, target_url, asset_id, asset_number,
class_id, fields (FactKey → tatsächlicher Definitionspfad, maximal16, eindeutige Zielpfade).
HTTP-Ziel wie KixSettings HTTPS-/API-URL-Regeln; weder freie Endpunkte noch Credentials.
Manifestdigest/subject und vollständige lokale Lesefeldfreigabe vor Auth prüfen.
Binding ist manuelle Zuordnung, kein unabhängiger Identitätsbeweis.

Bei partial/failed Quelle nur blockierter Bericht, keine Konfiguration/Auth/Netzwerk.
Bei complete erst Lesekonfiguration laden und API-Ziel gegen Binding normalisiert vergleichen.
AssetPolicy begrenzt gemappte Pfade je Klasse. Kein Fallback auf Writer/Seed.

Vier GETs: Asset-Metadaten → gebundene letzte Version/Data/Definition → aktuelle
Klassendefinition → Asset-Metadaten erneut. Maximal6 HTTPs inkl.Auth/Logout, vorhandene
Timeouts/2-MiB-Grenzen. Asset-ID/Nummer/Klasse müssen passen; Versions-ID positiv;
aktuelle/Version-Schemadefinition identisch. Frische Metadaten müssen vollständig mit
der ersten Projektion übereinstimmen; sonst Abbruch ohne Retry. Keine atomare Snapshot-Garantie.

Pro Feld: not_provided, unknown, same, fill_candidate (KIX leer), conflict (KIX nichtleer
abweichend). Bekannte Werte gegen tatsächlichen Feldtyp/Länge/Kardinalität validieren.
O/fehlend erhält bestehende Werte. Alle Konflikte bleiben Review; keine „neueste Quelle gewinnt“-
Regel. Alters-/Wahrheitsprüfung wird nicht behauptet; freshness_checked=false.
Nicht verarbeitete Manifest-Beziehungen als unprocessed_relation_count ausweisen.
Raw-Data bleibt intern; optionale private Reportdatei enthält nur ausgewählte Vorher-/Quellwerte,
Digests und gebundene Metadaten. Standard-STDOUT nur Zähler und Status, keine Werte/IDs/URLs.
ready_for_write bleibt false, review_required true. Keine Asset-Schreibvorschläge erzeugen.

## Abnahme

Synthetische YAML/Review/Export/CLI-, Datei-/Parser-/Evidence-/Digest-/Policy-Grenzen,
Mock-HTTP-Erfolge/Fehler/Identitäts-/Versions-/Schemadrift und Source-Teilstatus prüfen.
Echter CLI-Prozess für Offline-Export; neue MCP-Tools werden nicht registriert.
Keine echten Geschäfts-Schreiboperationen. Live-Abgleich nur mit expliziter vorhandener
Zuordnung und vorhandenen Lesefeldrechten; fehlender positiver Live-Nachweis bleibt offen.
