# D2a Kontaktreferenzen lesen – Implementation Plan

**Goal:** Einzelne Contact-Attribute als gebundene Kontakt-IDs lesend ausgeben.
**Architecture:** neue Leserpolicy in asset_config.py, reine Feld-/Wertprüfung in
models/asset_contacts.py, Erweiterung von kix_get_asset_attributes; keine API-Änderung.
**Tech Stack:** Python 3.13/uv/Pydantic/HTTPX MockTransport/FastMCP.

Abendlauf 17.12.2026, Branch `claude/asset-kontaktreferenzen-lesen`, Pull Request statt
main-Push; keine Version/Tag/Release.

- [x] Belege im Backend-Quelltext (Contact/Organisation-Typmodul, CMDB/Common,
  ConfigItemVersionGet) sammeln und in docs/kix-api-analysis.md festhalten.
- [x] Entwurf: [D2a](../specs/2026-12-17-asset-contact-references-design.md).
- [x] Rote Tests: Policy-Grenzen, Default aus, Pfad-/Typ-/Kardinalitäts-/Gruppenprüfung,
  Wertvertrag set/empty/invalid ohne Rohwert, nur Kontaktprofil, keine Zusatz-GETs,
  Contact bleibt in KIX_ASSET_FIELDS/Writer nicht unterstützt, Kontextschlüssel,
  CMDB-Profil liefert leeres Kontaktprofil.
- [x] Implementierung bis grün, Ruff/Format, volle Prüfkette, 100 % Coverage.
- [x] ROADMAP, AGENTS.md-Abschnitt und Bedienhinweis ergänzen.
- [ ] Review durch Martin, Merge-Entscheidung; Desktopdialogfeld und D2b separat.
