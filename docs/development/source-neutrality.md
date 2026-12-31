# Herkunftsangaben an Vorschlägen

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

## Alte Vorschläge

Vorschläge aus 0.22 und 0.23 können Herkunftsangaben im älteren Feld `intake` enthalten. Sie bleiben
lesbar, und ihre Prüfsummen ändern sich nicht; `provenance` wird nur geschrieben, wenn es belegt ist.
Beide Formen zugleich sind verboten. Vorschläge, Freigaben, offene Vorgänge und Quittungen werden weder
umgeschrieben noch neu freigegeben.

Der CMDB-Import, der dieses Feld gefüllt hat, und der YAML-Beispieladapter wurden nach 0.41 entfernt.
Eigene Programme wandeln ihre Quelldaten selbst um und nutzen den Weg oben.
