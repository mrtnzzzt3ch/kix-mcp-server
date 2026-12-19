# D2b Kontaktreferenzen schreiben – Implementation Plan

**Goal:** Einzelne Contact-Attribute über gebundene, lokal freigegebene Kontakt-IDs sicher
anlegen/ändern, mit frischer Kontaktprüfung vor POST und Rückprüfung danach.
**Architecture:** neutrale Modelle in models/asset_contact_writes.py, Writerprofil in
asset_config.py, feste Writer-Client-Methode auf GET /contacts/{id}, Bindungshelfer
writes/asset_contacts.py analog writes/asset_choices.py, optionaler `contact_guard` an
AssetProposal; bestehende Writer-/CLI-/Workbench-Abläufe.
**Tech Stack:** Python 3.13/uv/Pydantic/HTTPX MockTransport/FastMCP.

Abendlauf 17.12.2026, Branch `claude/asset-kontaktreferenzen-schreiben` (baut auf D2a/PR #3
auf), Pull Request statt main-Push; keine Version/Tag/Release. Entwurf:
[D2b](../specs/2026-12-17-asset-contact-writes-design.md).

- [x] Belege im Backend-Quelltext (Contact::ValidateValue, CMDB/Common _CheckData/_CheckValue/
  ConvertDataToInternal/_RestorePreviousValue, ConfigItemCreate/ConfigItemVersionCreate,
  ContactGet) in docs/kix-api-analysis.md; Befund „Update validiert nicht“ gekennzeichnet.
- [x] Entwurf mit Advocatus-Diaboli-Abschnitt.
- [x] Teilschritt 1: neutrale Modelle (`ContactSelection`, `ContactFieldPolicy`,
  `ContactRef`, `ContactDisplay`, `ContactGuard`, `contact_id`, `contact_valid`) mit
  Tests vor Implementierung; noch nicht verdrahtet, keine Konfigurationsvariable aktiv.
- [x] Rote Tests Writerprofil `KIX_WRITE_ASSET_CONTACT_FIELDS`: Default `{}`, Grenzen
  (≤10 Klassen, 1–20 Pfade, 1–100 eindeutige strikte IDs), Pfad zusätzlich in
  `KIX_WRITE_ASSET_FIELDS`, Kontextmodus/Writer-Workbench/Dialog explizit, kein Leserfallback.
- [x] Teilschritt 2: Writer-Client-Mixin `get_contact_ref` (api/asset_contact_refs.py):
  nur GET contacts/{id}, `fields=Contact.ID,Contact.ValidID`, keine Includes, strikte ID vor
  Request, Antwort-ID-Bindung, 401/403/404 als KixHTTPError mit Status. Tests vor
  Implementierung (rot → grün); noch in keinen Writer-Client eingemischt.
- [x] Rote Tests Schema/Validierung (siehe Entwurf „Integrationsentscheidung Schema“:
  `supported` bleibt false, explizite Contact-Pfadmenge): Contact nur bei profiliertem Pfad als Writerfeld,
  Strukturgrenzen wie D2a, Argument `{contact_id}` strikt; `null`/`""`/Text/0/bool/Float
  abgewiesen; ohne Profil bleibt Contact unsupported (bestehende Tests unverändert).
- [x] Rote Tests Bindung: alle nichtleeren Contact-Werte (neu und erhalten) müssen in der
  Allowlist und gültig (ValidID 1) sein; max 20 Felder/40 GETs/Schema-GET/30-s-Budget;
  Vorher nur für ausgewählte Änderungen; keine Namen in Plan/Vorschau.
- [x] Rote Tests Plan/Digest: `contact_guard` None ausgelassen, bestehende Digest-Fixtures
  (auch mit `choice_guard`) unverändert; Guard nur bei nichtleeren Contact-Werten.
- [x] Rote Tests Approve/Execute: Profilwechsel blockiert offline; Kontakt-Drift, ValidID-
  Wechsel, 403/404 vor POST blockieren ohne Pending; 401/Transport abbrechen; genau ein POST;
  Rückprüfung logisch (int/kanonischer String), Abweichung lässt Pending unklar, kein Retry.
- [x] MCP-Discovery/Call der bestehenden Asset-Write-Tools mit `{contact_id}`; echter
  STDIO-Prozess; Desktop-/Workbench-Leerfelder ausgelassen.
- [x] Implementierung bis grün, volle Prüfkette, 100 % Coverage (19.12.2026); unabhängiges Review offen.
- [x] .env.example, docs/asset-contact-references.md (Schreibabschnitt),
  docs/kix-account-setup.md (Kontakt-Leserechte des Writers), ROADMAP, AGENTS.md.
- [x] Betreiberentscheidungen 19.12.2026: Writer darf Kontakte lesen, erhaltene Kontakte mitprüfen, ValidID 1 = gültig.
- [ ] Betreiberprüfung: Writer-Rolle mit GET /contacts, ValidID-Bedeutung, Live-Pilot nur
  nach operationsbezogener Freigabe.

## Entscheidungen

- Naheliegendste Lesart des Auftrags: Writerprofil mit expliziter ID-Allowlist analog
  `item_ids`; keine Namensauflösung, kein Leeren.
- Retain-Werte streng geprüft (D1-konsistent); Alternative im Entwurf als Entscheidung für
  Martin markiert.
- Abendlauf liefert Belege, Entwurf, Plan und Teilschritte 1–2; restliche Schritte offen.
  Grund: Verdrahtung muss atomar erfolgen (Profil, Schema, Bindung an allen fünf Stellen,
  Rückprüfung, Toolargument); eine Teilverdrahtung könnte Kontaktprüfungen umgehen. Die
  Schemaintegration berührt Leser-, Identifikations- und Abgleichspfade und braucht eigene
  Kompatibilitätstests.
