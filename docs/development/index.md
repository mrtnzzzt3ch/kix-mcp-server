# Entwicklung

Für alle, die am Programm arbeiten. Anwender finden alles Nötige in den [Anleitungen](../index.md).

## Einrichten und prüfen

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```

Desktop-Paket bauen und prüfen:

```sh
uv run --frozen python scripts/build_desktop_bundle.py
uv run --frozen python scripts/check_desktop_bundle.py
```

Tests nutzen nur erfundene Daten und nachgebildete Antworten, nie ein echtes KIX.

## Regeln und Aufbau

- [Verbindliche Entwicklungsregeln](../../AGENTS.md)
- [Produktgrenze und Aufbau](project-boundaries.md): was hineingehört und was nicht
- [Herkunftsangaben an Vorschlägen](source-neutrality.md)

## Belege

- [KIX-API-Analyse](kix-api-analysis.md): welche Schnittstellen benutzt werden und woher sie belegt sind
- [Integrationsnachweis](integration-validation.md): was wann live geprüft wurde. Ein Protokoll; ältere
  Einträge beschreiben den damaligen Stand.
- [Entwürfe und Pläne](../superpowers/): je Funktion, zum Zeitpunkt der Entwicklung

## Werkzeuge im Terminal

Eigenständige Hilfen für besondere Fälle, für den normalen Betrieb nicht nötig:

- [Testdatengenerator](seed-generator.md) (`kix-seed`)
- [Import-Prüfung für CMDB-Daten](cmdb-intake.md), [Abgleich](cmdb-systemanalyse-bridge.md) und
  [Änderungsvorschau](cmdb-asset-preview.md) (`kix-cmdb`)
- [Entwurf für einen Entwickler-Werkzeugkasten](developer-toolkit.md)
