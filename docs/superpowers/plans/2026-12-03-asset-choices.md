# D1 Auswahlfelder Implementation Plan

**Goal:** Gebundene einzelne GeneralCatalog-Werte sicher lesen, prüfen und schreiben.
**Architecture:** neutrale Choice-Modelle, Schemaerweiterung, fester API-Mixin, gemeinsame
Bindingshelfer, bestehende Writer/CLI/Workbench; zusätzliche Guards nur für neue Choicepläne.
**Tech Stack:** Python3.13/uv/Pydantic/HTTPX MockTransport/FastMCP.

Autonome Inline-Ausführung gemäß Nutzerfreigabe. Routineplanung ohne Freigabeschleife.

- [x] Rote Schema-/Wert-/Policy-/MCP-/Writer-Grenztests festhalten.
- [x] Choice-Modelle, Policies und feste Katalog-GETs implementieren.
- [x] Leserwerkzeuge und typisierte Auswahlargumente, Vorschau/Guards einbinden.
- [x] Execute/Approve/Validation/Readback und alte Digestverträge absichern.
- [x] Desktop und native installierte Runtime, Quellen und Bedienung ergänzen.
- [x] Unabhängiges Review und vollständige Pflichtprüfungen/100% Coverage.
- [x] Fast-forward main, Featuretag/Release, CI und tatsächliche Nachweise.


## Entscheidungen und Prüfungen

- Autorisierung: D1-Entwurf im Chat, ausdrückliche Umsetzungsfreigabe. Routineplanung autonom.
- Ruling: separate Readerkatalogbindung und Writer-ID-Liste, keine Namens-ID-Umkehrung.
  Typisierte Auswahl in bestehenden Argumenten, kein freier Payload oder neuer Geschäfts-POST.
- Ruling: beobachtete kanonische String-/Integer-ID privat erhalten; gleiche logische Auswahl
  kein Typwechsel. Readback normalisiert nur den Vergleich, nie Text oder alte Digests.
- Ruling: inaktive/unaufgelöste alte IDs explizit ersetzbar, ungültige erhaltene Payloadwerte
  blockieren. Backend-ItemList verlangt gültige Einträge und wahrheitswertigen Namen/Klasse.
- Red/Green: neue Tools zunächst fehlend; Cache-Klassenverwechslung und fehlende neue
  Desktopprofile zuerst reproduziert, anschließend korrigiert. Auch Name/Klasse"0" zuerst
  fehlschlagend geprüft; gemäß konkretem Backendvalidator abweisen.
- Review: keine zusätzlichen Produktionsfehler; Cachekorrektur und Namensgültigkeit bestätigt.
- Lokal1.522 Tests/100% Statement-/Branch-Coverage, zwei bekannte Authlib-Warnungen.
  Ruff, Format, beide Builds, Distributionsgrenzen, MCPB und installierte Core-Runtime
  mit echtem STDIO/CLI erfolgreich. Fehlender Runtime-Mock durch Netzwerksperre erkannt,
  behoben und wiederholt geprüft. Kein produktiver Netzwerkzugriff oder GUI-Pilot.
- Ubuntu-/macOS-CI und Veröffentlichung folgen; Betreiber-/Live-Prüfungen separat offen.


Veröffentlichung: `dc8ae546246ba17175968e38c45036c24e6451c8`, Fast-forward main.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183120973) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183930165) Ubuntu/macOS
erfolgreich. [v0.33.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.33.0)
mit geprüftem macOS-Tag-Artefakt und Prüfsumme veröffentlicht. Keine Tag-Umschreibung.
Die oben angekündigte CI ist damit erfolgreich; Betreiber-/GUI-/Live-Prüfungen bleiben offen.
