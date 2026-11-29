# CMDB-Eingang aus Audit, Systemanalyse und Kali

Stand 29.11.2026. Nutzerentscheidung: KIX ist die maßgebliche CMDB, GitLab hält Nachweise.
Dies ersetzt die im Systemanalyse-Entwurf vorgeschlagene Führung über CI-YAML-Dateien.

## Begrenzter erster Schritt 0.20

Ein separates lokales `kix-cmdb inspect <datei.json>` prüft einen normalisierten
Austauschdatensatz. Keine KIX-Konfiguration, Authentifizierung, Netzverbindung, Shell-
Ausführung, Dateienänderung oder automatische Vorschlagserzeugung. JSON ist die neue
Anschlusskonvention; die beigefügten Markdown-/YAML-/Python-Dateien werden nicht direkt
importiert oder ausgeführt. Die Producer müssen einen entsprechenden Export liefern.
Der Systemanalyse-YAML-Entwurf wird nicht als bereits implementierter Vertrag ausgegeben.

## Vertrag 1

- Root: contract_version=1, source, subject, facts, relations. Unbekannte Felder ablehnen.
- source: kind=audit|systemanalyse|kali; reference als unverfolgter Quellenbezeichner,
  revision als Quellenversion, observed_at als ISO-Zeit mit Offset; run_status=complete|partial|failed.
- subject: namespace und key als kanonische lokale Bezeichner (1–64 Zeichen,
  Kleinbuchstaben/Ziffern/Punkt/Unterstrich/Bindestrich, alphanumerischer Anfang).
  Diese Identität ist keine KIX-ID und kein Nachweis eines eindeutigen Assets.
- facts: 0–100 Einträge; key aus name, manufacturer, model, serial_number, fqdn,
  mac_address, ip_address, operating_system, os_version, firmware_version, purpose,
  platform, resources, backup, support_end, criticality. Keine doppelten key-Werte.
- Fact.value: String <=2000 Zeichen, Liste mit 1–16 solchen Strings oder null.
  evidence: kind=G|A|O, reference und observed_at. G bedeutet nur als gesehen deklariert;
  A bedeutet Nutzerangabe, nicht Annahme. Bei G/A sind nichtleere Quelle, Zeit mit Offset
  und nichtleerer Wert Pflicht. O verlangt null ohne Quelle/Zeit; keine Löschabsicht.
- relations: 0–100 Einträge mit target (namespace/key), direction=braucht|wird_gebraucht_von,
  relation_type=laeuft_auf|nutzt|steuert|sichert|verbunden|enthaelt und evidence.
  Keine Selbstkante oder doppelte Kombination aus Ziel/Richtung/Typ. Keine KIX-Linktypen erraten.
- Strings mit Bezeichner-/Quellenfunktion sind nichtleer und ohne Steuerzeichen.
  Zeilenumbrüche in Fact-Texten dürfen als Daten erhalten bleiben; nichts wird ausgeführt.
- Zeitzonen-/Quellenpflicht ist eine neue Exportkonvention, kein nachträglich behaupteter
  Inhalt vorhandener G/A/O-Freitextnachweise. Alte Angaben ohne diese Daten brauchen Review.

## Eingangs-/Ausgangsgrenze

Nur reguläre JSON-Dateien, maximal 1 MiB; finalen Symlink abweisen, nonblocking öffnen
und Dateityp am Descriptor prüfen. Keine Garantie atomarer Auflösung aller Elternpfade.
UTF-8, doppelte JSON-Schlüssel und NaN/Infinity abweisen; keine YAML-Tags, Imports oder eval.
Fehlerausgabe fest und redigiert, keine Dateiinhalte, Quellwerte oder ValidationError-Details.

STDOUT enthält nur contract_version, input_sha256, source_kind, source_run_status,
fact_count, declared_seen, declared_reported, unknown, relation_count,
review_required=true und ready_for_write=false. Keine Namen, Werte, Quellenpfade oder IDs.
Exit 0 bedeutet gültiges Format, auch bei partial/failed; niemals erfolgreiche Erhebung
oder Schreibfreigabe. Exit 2 bedeutet ungültiger/unlesbarer Eingang. CLI schreibt keine Datei.

## Anschluss an KIX, bewusst noch nicht Bestandteil von 0.20

Source namespace/key wird erst nach expliziter Bestandszuordnung an API-Ziel, ClassID,
Asset-ID und Nummer gebunden. Name/IP/MAC alleine reichen nicht. Fehlende/mehrdeutige
Identität blockiert Änderungen und automatische Ersatzanlagen.

Danach: belegtes Klassenschema + lokale Feldprofile → deltaweise Asset-Vorschau →
bestehendes unabhängiges show/approve → Ausführung/Rückprüfung. O/fehlend löscht nichts;
Konflikte und Teil-Erhebungen begründen keine Abwesenheit. Pflichtfelder nicht erfinden.
GitLab-Nachweise bleiben erhalten; KIX-Stammdaten nicht durch einen zweiten Master überschreiben.

Asset–Asset-Verknüpfungen, FAQ-Publikation sowie fachliche Incident-/Change-/Case-Verträge
werden getrennt entwickelt. Ein Versions-/CVE-Hinweis ist kein automatisch bestätigter Incident.

## Abnahme

Synthetische Tests für alle Producer, G/A/O, unbekannte Werte, Teil-/Fehlerläufe,
Kanonisierung/Identität, Beziehungen, Grenzen, Doppelschlüssel, Symlinks/FIFO/Größe,
redigierte Fehler, CLI-Erfolg/Fehler und Netzwerkverbot. Vollständige Projektprüfungen,
unabhängige Nachprüfung, Veröffentlichung mit tatsächlichem CI-Nachweis.
