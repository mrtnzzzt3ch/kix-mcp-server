# Asset-Identifikation Implementation Plan

**Goal:** Paket C quellenneutral, lesend und begrenzt umsetzen.
**Architecture:** separate Identity-Modelle/Policy, fester API-Client, MCP-Tool und vorhandene
Schema-/Versionsprojektion. Keine Änderung der normalen Suche oder Schreibpläne.
**Tech Stack:** Python3.13, uv, Pydantic, HTTPX MockTransport, FastMCP.

Ausführung inline gemäß Nutzerfreigabe; Routineplanung autonom.

- [x] Schema-/Policy-/Such-/Kandidatenfälle zuerst als rote Tests festhalten.
- [x] Suchbarkeit, Identity-Policy, Modelle und API-/MCP-Funktion implementieren.
- [x] Grenzen, Schema-/Metadatendrift,403/404 gegenüber401, Timeouts und Datenschutz prüfen.
- [x] Desktop/Dateikontext/Modul-Discovery und native installierte Runtime ergänzen.
- [x] API-Belege, Bedienung, AGENTS und Roadmap pflegen.
- [x] Unabhängiges Review, vollständige Pflichtprüfungen/100% Coverage, Distribution/MCPB.
- [x] Fast-forward main, Featuretag, CI und Release; tatsächliche Ergebnisse nachtragen.


## Entscheidungen und Nachweise

- Autorisierung: Entwurf im Chat, anschließend ausdrücklicher Umsetzungsauftrag.
  Routineplanung und Veröffentlichungsabschluss autonom gemäß AGENTS.
- Ruling: separate Klassen-/Feldfreigabe plus bestehende Wertfreigabe; Nummer-only benötigt
  den expliziten Identity-Klassen-Opt-in, keine Attributwertfreigabe. Keine Feldsemantik raten.
- Ruling: keine normale Asset-Suche erweitern; aggregierter Kandidatenaufruf dokumentiert
  getrennte Suchtreffer und strikte lokale Vergleiche. Keine automatische Auflösung.
- Red/Green: neue Client-/Tool-Funktion zunächst fehlend, fehlende Versions-ID und neue
  Desktopprofile zuerst fehlschlagend; nach Implementierung gezielte Fälle erfolgreich.
- Review: kein Produktionsbefund; zusätzliche Rückprüfungs-/Gruppen-/Policywiderrufsfälle
  abgesichert. Keine produktiven Zugriffe. Direkte Quellbelege für XMLData-Suche beibehalten.
- Lokal1.454 Tests/100% Statement-/Branch-Coverage; zwei bekannte Authlib-Warnungen.
  Ruff, Format, beide Builds und Distributionsgrenze erfolgreich. MCPB und isoliertes
  Core-Wheel mit echtem STDIO-Identifikationsaufruf ohne Dev-Paket auf macOS bestätigt.
- Native Linux-/GUI-/Live-Betreiberabnahme bleibt getrennt; Ubuntu-CI folgt vor Release.


Veröffentlichung: `60d90083ae84d2097281b9f0b67217d680a624fb`, Fast-forward main.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47166513295) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47167055954) auf
Ubuntu/macOS erfolgreich. [v0.32.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.32.0)
mit verifiziertem macOS-Tag-Artefakt und Prüfsumme veröffentlicht. Keine Tag-Umschreibung.
Die oben angekündigte Ubuntu-CI ist damit erfolgreich; Betreiber-/GUI-/Live-Pilot bleibt offen.
