# Plan E1: Asset–Asset-Verknüpfungen lesen

Entwurf: [Design](../specs/2026-12-17-asset-relations-design.md). Abendlauf vom
17.12.2026, Branch `claude/asset-beziehungen-lesen`, Pull Request statt main-Push.

1. Belege in `docs/kix-api-analysis.md` (erledigt; nicht live verifiziert).
2. Tests zuerst (`tests/test_asset_relations.py`, `tests/test_modules.py`):
   - Modul nicht im Default, Discovery/Call nur bei expliziter Auswahl.
   - Feste Suche/Filter/Sortierung, ausgehend/eingehend, Peer unavailable 403/404,
     401/500 kein Teilerfolg, Quelle/Links verweigert, Selbstlink, fremde Paare,
     Seitengrenzen, ID-Validierung vor Netzwerk, maximal 22 GETs, keine Includes/Writes.
3. Implementierung: `LinkClient.list_asset_asset_links`, verallgemeinerte Paarprüfung in
   `api/links.py`; Werkzeug in `tools/links.py`; Registry `asset_links` außerhalb von
   `DEFAULT_MODULES`, `ModuleSettings.max_length` auf 16.
4. Doku: `docs/asset-relations.md`, `docs/modules.md`, Roadmap E1, AGENTS.md-Abschnitt.
5. Prüfkette `uv sync --locked`, Ruff check/format, `pytest --cov` (100 %), `uv build`;
   Pull Request gegen main. Keine Version/Tags/Release.

Offen nach E1: E2 Linktypen/Richtungsnamen mit Gate und Betreiberprüfung; native Linux-/
macOS-Abnahme; Live-Nachweis nur nach gesonderter Freigabe.
