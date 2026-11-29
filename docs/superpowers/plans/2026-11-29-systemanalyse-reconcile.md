# Systemanalyse Asset Reconciliation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Export aus dem Systemanalyse-Entwurf und lesender, quellgebundener Asset-Vergleich.
**Architecture:** Eigene Modelle/Adapter/Abgleichschicht; bestehender CLI-Dispatcher und
AssetDetailClient/AssetPolicy wiederverwendet. Keine neuen KIX-Routen oder Writer.
**Tech Stack:** Python3.13, uv, Pydantic, PyYAML6, HTTPX, pytest/Ruff.
**Spec:** [Design](../specs/2026-11-29-systemanalyse-reconcile-design.md).

## Global Constraints

- KIX führend, GitLab Nachweise; keine Geschäfts-Writes/automatischen Zuordnungen/Retrys.
- Parser <=1 MiB/2000 Events/12 Ebenen, SafeLoader ohne Tags/Anker/Aliase/Merges/Duplikate.
- Review bindet source_sha256/subject und strukturierte G/A/O-Evidence; keine erfundenen Zeiten.
- Binding bindet Manifestdigest/API-Ziel/Asset-ID/Nummer/Klasse und erlaubte Feldpfade.
- Vier GETs, rohe Version-Data intern, öffentliche Ausgabe nur Zähler/Digests/Status.
- Private Dateien neu/0600, kein Überschreiben; ready_for_write bleibt false.

## Review Focus

1. Freitext-G ist keine strukturierte Zeit/Quelle; O darf kein bekannter Wert werden.
2. YAML-Tags/Aliase/Mehrfachdokumente und nichttextuelle/duplizierte Keys blockieren.
3. Review/Binding zu anderen Bytes, Identitäten oder API-Zielen darf keine Probe auslösen.
4. Rechte-/Schema-/Versions-/Metadatenfehler dürfen nicht als leere erfolgreiche Deltas erscheinen.
5. Partial/failed Source und optionaler Report dürfen kein zusätzliches Lesen/Schreiben freigeben.

## Task 1 – Offline-Adapter

Files: models/cmdb_reconcile.py, cmdb_export.py, cmdb_files.py, tests/test_cmdb_export.py.
Interfaces: export_systemanalyse(raw:bytes, review_raw:bytes)->(IntakeManifest,dict);
read_local(path, suffixes)->bytes; write_private_json(path,data)->None.

- [x] Rote Tests für Digest/Review/G/A/O/fehlende Pfade/Parsergrenzen/Dateischutz schreiben.
- [x] Strikte Review-/Binding-Modelle, kontrollierten YAML-Parser und Adapter implementieren.
- [x] Outputvertrag erneut validieren; Dateihilfen und zielgebundene synthetische Beispiele prüfen.

## Task 2 – Lesender Abgleich

Files: cmdb_reconcile.py, tests/test_cmdb_reconcile.py.
Interface: async compare_manifest(raw:bytes,binding_raw:bytes)->dict.

- [x] Mock-HTTP-Tests für alle Feldzustände, Source-Abbruch vor Konfiguration/Auth,
  Digests/Policy/API-Ziel, Rechtefehler, falsche Identitäten, Schema-/Versionsdrift zuerst.
- [x] Vorabprüfung und vier feste AssetDetailClient-GETs implementieren;
  selected_attributes/validate_paths/validate_value wiederverwenden.
- [x] Öffentliche Summary und privater projizierter Report trennen; keine Writer-Imports.

## Task 3 – CLI und Abschluss

Files: cmdb_intake.py, pyproject.toml/uv.lock, tests/test_cmdb_export.py,
docs/cmdb-systemanalyse-bridge.md, examples/, README/ROADMAP/AGENTS/API-/Integrationsnachweis.

- [x] CLI export-systemanalyse/compare lazy ergänzen; bisheriger inspect-Pfad bleibt offline.
- [x] Echte CLI-Prozesse und Mock-Abgleich, Beispiel-Digests und lokale Dokumentlinks prüfen.
- [x] locked Sync, Ruff, volle pytest-Coverage, Build und unabhängiges Review.
- [x] Dauerfreigabe: commit/main fast-forward/tag/push/CI, echte Ergebnisse nachtragen;
  Doku-Folgecommit prüfen, keinen Tag umschreiben.

## Ausführungsnachweis

Task1/2 zunächst mit fehlenden Modulen rot, anschließend fachliche Parser-/Binding-/Delta-Tests grün.
CLI-Export als eigener Prozess zunächst rot (fehlendes Subcommand), danach grün.
Ruling: Beziehungen nur explizit als zurückgestellt zählen; keine semantisch erfundene KIX-Kante.
Zusätzlicher roter Test für sichtbare unverarbeitete Manifest-Beziehungen, danach Zähler ergänzt.
126 fokussierte Tests; 1034 Gesamttests/100 % Coverage; Ruff/Build erfolgreich.
Unabhängiges Review ohne Befunde. Fehlendes lokales Leserprofil nach konkreter Nutzerfreigabe
auf zwei Felder ergänzt; technischer Live-Readback-Gesamtfluss erfolgreich, kein echter Skill-Lauf.
Release v0.21.0 als historical-commit veröffentlicht; main-/Tag-CI auf Ubuntu/macOS erfolgreich.
