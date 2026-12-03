# CMDB A+B: Discovery und Vorschlagsprüfung

Beauftragt am 03.12.2026 zur autonomen Umsetzung. Quellenadapter und C–G bleiben außerhalb.
Architektur: vorhandene API-/Modell-/Tool-Schichten erweitern, keine neue Betriebsart.

## A

Drei begrenzte Katalogwerkzeuge im Modul assets lesen Klassen und die zwei festen
GeneralCatalog-Klassen für Deployment-/Incident-Zustände. ID/Name/ValidID, bei Zuständen
zusätzlich Class zur strengen Antwortbindung. Keine Includes/Preferences oder frei wählbare
Kataloge. Eigenes standardmäßig deaktiviertes KIX_ASSET_DISCOVERY_ENABLED vor Auth prüfen.
Schema-Erkundung über KIX_ASSET_SCHEMA_CLASS_IDS unabhängig von Wertprofilen; bisherige
KIX_ASSET_FIELDS-Freigaben bleiben kompatibel. Strukturierte Definitionen bleiben intern,
Defaults/DefinitionString werden nicht ausgegeben/ausgeführt. Katalogzugriff beweist keine
Objekt-/Schreibrechte; ValidID wird unverändert ausgegeben, nicht als universeller Wahrheitswert.

## B

Zwei nicht persistierende Prüfwerkzeuge unter asset_create/asset_update. Optionale Werte
ermöglichen unvollständige Vorschläge. Eigener Writer wie Prepare, keine Reader-Fallbacks.
Bei deaktivierter Operation redigierter Policy-Befund vor Auth. Sonstige Konfigurations-,
Transport-/HTTP- und Datenfehler bleiben Fehler, kein scheinbar bestandener Teilcheck.
Gemeinsame reine Prüflogik sammelt Feld-, Pflicht-, Status- und Namensbefunde, ohne Werte
oder Defaults zurückzugeben. Updates lesen private Bestandsdaten und blockieren komplexe
Werte/Definitionsdrift wie bisher. Nicht ausgewählte Werte erhalten. ready_for_prepare ist
nur eine vergangene technische Prüfung, keine Freigabe, Reservierung oder Wahrheitsgarantie.
Prepare verwendet dieselbe Prüflogik und erstellt weiterhin ausschließlich die bisherigen
gebundenen Pläne. Digests/Approvals/Pending/Execute unverändert.

## Plattform und Nachweise

Native Linux-Anleitung zuerst; bestehender Core-/CLI-Weg auf macOS und Linux, Workbench
separat. Ubuntu-CI führt isolierte Runtime-/STDIO-/CLI-Prüfung ohne Dev-Paket aus.
Lokaler Linux-Docker-Daemon fehlt; kein nativer Betreiber-/GUI-/Live-Nachweis behauptet.

Risiken: Katalogsicht ist keine Assetberechtigung; Search/Pagination kein Snapshot;
strukturierte Prüfung darf Fehler oder unlesbare Bestandsdaten nicht in ready umdeuten.
