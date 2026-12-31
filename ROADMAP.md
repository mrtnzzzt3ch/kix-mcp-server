# Roadmap

## Schwerpunkt ab 19.12.2026: Schreibfunktionen aufholen

Bestandsaufnahme: 35 der 47 Core-Werkzeuge lesen; die übrigen bilden fünf
Schreibvorgänge ab (Ticket anlegen, interne Notiz, Status, Asset anlegen, Asset ändern).
Seit 0.11 kam kein neuer Schreibvorgang hinzu, nur zusätzliche Feldtypen (D1). Ziel ist ein
MCP, mit dem KIX als führendes System für Tickets und CMDB **gepflegt** werden kann, nicht
nur gelesen.

**Reihenfolge seit 25.12.2026 (Betreiberentscheidung): zuerst der durchgehende Nutzen.** Bisher
entstand Funktion für Funktion, ein echter Bestand wurde nie übernommen. Deshalb jetzt:

1. **Sammelfreigabe (6b)**, weil jede Bestandsübernahme sonst an Einzelfreigaben scheitert.
2. **Bestandsübernahme (Schritt 5)** auf einem Testsystem. Behoben wird, was dabei stört; offene
   Abnahmen aus 1 bis 3 laufen mit, soweit der Bestand sie braucht.
3. **Release** mit den dabei bewährten Funktionen und einer allgemeinen Schritt-für-Schritt-
   Anleitung, mit der andere Anwender ihren eigenen Bestand übernehmen können.

Danach: FAQ-Artikel (4), übriger Stapelbetrieb (6a, 6c), restliche Linux-Abnahme.

Die Schritte im Einzelnen; ihre Nummern bleiben als Kennung bestehen:

0. [ ] **Ticket-Kataloge lesen** (`kix_list_ticket_catalogs`): Namen von Queue, Status,
   Priorität und Typ in IDs auflösen. Befund aus dem Modelltest: ohne das Werkzeug fragen
   Modelle nach IDs oder raten sie.
   - [x] Implementiert und synthetisch getestet.
   - [x] Live auf dem Testsystem geprüft (21.12.2026, Feldformen und Leserrechte).
   - [x] Release 0.40.0 mit `kix_list_ticket_catalogs` (Desktop-Paket: 45 Werkzeuge).
1. [ ] **Verknüpfungen schreiben (F, mit E2 soweit nötig):** Ticket–Asset und Asset–Asset
   anlegen und lösen, gebunden an Quelle, Ziel, Typ und Richtung; vorher E1 live prüfen.
   - [x] F1 implementiert (opt-in `link_writes`, [Bedienung](docs/link-writes.md)),
     synthetisch getestet, 100 % Coverage.
   - [x] F1 live auf dem Testsystem (19.12.2026): anlegen, Duplikat, entfernen.
   - [x] Release 0.38.0 mit F1.
   - [x] Workbench-Helfer und Desktop-Paket für F1 (PR #23, ab 0.41;
     Anlegen Asset–Asset mit 0.41.0 in Claude Desktop belegt (31.12.2026,
     [Nachweis](docs/integration-validation.md#bestandsübernahme-teil-2-dienste-live-31122026)),
     Entfernen und Ticket–Asset mit diesem Release offen).
2. [ ] **D2b abschließen:** Kontaktreferenzen in Assets schreiben.
   - [x] Betreiberentscheidungen (19.12.2026), auf main neu aufgesetzt und vollständig
     verdrahtet ([Bedienung](docs/asset-contact-references.md#schreiben-d2b)).
   - [x] Live-Test auf dem Testsystem (19.12.2026): mehrwertiges Feld „Assigned Contact“.
   - [x] Release 0.39.0 mit D2b.
   - [x] Workbench-Helfer und Desktop-Paket für D2b: Profilfeld `asset.contact_fields` und
     Dialogfeld „Kontakte in Assets schreibend freigeben“, synthetisch getestet
     ([Bedienung](docs/asset-contact-references.md#im-desktop-paket-und-in-der-workbench));
     ab 0.41.
   - [ ] Abnahme mit echtem Claude Desktop und Testsystem.
3. [ ] **Ticketfelder ändern:** Queue, Priorität, Typ, Verantwortlicher/Besitzer – eigener
   Vorschau-/Freigabeablauf wie bei Statusänderungen.
   - [x] Entwurf mit Backend-Belegen und offenen Entscheidungen
     ([Entwurf](docs/superpowers/specs/2026-12-20-ticket-field-writes-design.md)).
   - [x] Betreiberentscheidungen (23.12.2026): mehrere Felder je Plan; Queue, Besitzer und
     Verantwortlicher gleich im ersten Schritt; geschlossene Tickets ablehnen.
   - [x] Implementiert als Opt-in-Modul `ticket_fields` und synthetisch getestet
     ([Bedienung](docs/ticket-field-changes.md)); am 24.12.2026 vor Schritt 0 gebaut
     (Ausnahme, mit dem Merge zu bestätigen), Befund kommt aus dem ersten Live-Lauf.
   - [x] Live-Test Prioritätswechsel auf dem Testsystem (24.12.2026, Claude Desktop,
     [Nachweis](docs/integration-validation.md#ticketfelder-ändern-live-prioritätswechsel-24122026-unveröffentlicht)).
   - [ ] Live-Test Queue, Typ, Besitzer, Verantwortlicher und mehrere Felder je Plan
     (Rechte, Antwortformen, Sperre, Benachrichtigungen).
   - [x] Workbench-Helfer und Desktop-Paket: Operation `set_fields`, Schalter und fünf
     Ziel-Listen im Paketdialog, synthetisch getestet; Abnahme mit echtem Claude Desktop offen.
4. [ ] **FAQ-Artikel schreiben:** anlegen und aktualisieren (bekannte Backend-Nebenwirkungen
   zuerst belegen).
5. [x] **Use-Case-Abnahme „Bestandsübernahme“:** eine kleine IT-Umgebung (Server, VMs,
   Dienste, zugehörige Tickets und Verknüpfungen) ausschließlich über den MCP in ein
   Testsystem übernehmen. Allgemeines Szenario im Sinne der
   [Produktgrenze](docs/project-boundaries.md), keine Produktvorgabe; konkrete Daten und
   Anwenderdetails bleiben außerhalb des Repos, hier steht nur ein bereinigter Nachweis.
   - [x] Teil 1 (25.12.2026): Hosts, VMs und ihre Zuordnung übernommen und zurückgelesen.
   - [x] Vorarbeit: Verweisfelder (Standort, Netz, Software) und Gruppen mit Unterfeldern
     (Netzwerkanschluss, Netzadresse, Produktversion) schreiben, synthetisch getestet
     ([Bedienung](docs/asset-references-and-groups.md)); ab 0.41.
   - [x] Vorarbeit live auf dem Testsystem (30.12.2026): Verweis, automatische Verknüpfung und
     Netzadresse ([Nachweis](docs/integration-validation.md#verweise-und-gruppen-in-assets-live-30122026-unveröffentlicht)).
   - [x] Netzwerkanschluss (Gruppe mit Auswahl- und Verweisfeld) live geprüft (30.12.2026).
   - [x] Helfer: ungeklärte Asset-Anlagen nach Betreiberbefund abschließen, live geprüft (30.12.2026;
     [Nachweis](docs/integration-validation.md#abgelehnte-asset-anlage-im-helfer-abgeschlossen-30122026-unveröffentlicht)).
   - [x] Verweisfelder, Gruppen und Abschluss auf main (31.12.2026, PR #31 und #32): Merge
     `8bdee36`, [CI 52936093886](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/52936093886)
     auf Ubuntu und macOS erfolgreich.
   - [x] Release 0.41.0 (Desktop-Paket: 52 Werkzeuge), 31.12.2026
     ([Nachweis](docs/integration-validation.md#release-0410-31122026)).
   - [x] Teil 2: Standorte, Räume und Netze, danach Hardware, Software und Dienste als eigene
     Assets, verknüpft mit ihrer VM.
     - [x] Netz, Computer und Hardware mit Netzwerkanschluss übernommen (30.12.2026;
       [Nachweis](docs/integration-validation.md#bestandsübernahme-teil-2-netz-computer-und-hardware-live-30122026-unveröffentlicht)).
     - [x] Dienste als eigene Assets, verknüpft mit ihrem Server (31.12.2026, Release 0.41.0;
       [Nachweis](docs/integration-validation.md#bestandsübernahme-teil-2-dienste-live-31122026)).
     - [x] Standort, Gebäude und Räume angelegt, Geräte ihrem Ort zugeordnet (31.12.2026,
       Release 0.41.0; [Nachweis](docs/integration-validation.md#bestandsübernahme-teil-2-standorte-und-räume-live-31122026)).
     - [x] Programme mit Version als eigene Assets, auf ihrem Computer eingetragen (31.12.2026,
       Release 0.41.0; [Nachweis](docs/integration-validation.md#bestandsübernahme-teil-2-software-live-31122026)).
   - [x] Vom Betreiber abgenommen (31.12.2026): In KIX ist sichtbar, welche VM auf welchem Host
     läuft und welcher Dienst daran hängt
     ([Nachweis](docs/integration-validation.md#bestandsübernahme-abnahme-durch-den-betreiber-31122026)).
   - [x] [Anleitung für andere Anwender](docs/inventory-transfer.md) mit erfundenem Beispielbestand;
     die Beispielwerte sind gegen den Code geprüft, der Beispielbestand selbst ist nicht live
     durchgespielt.
6. [ ] **Stapelbetrieb ohne MCP-Client:** vorbereitete Pläne auch ohne Modell ausführen und
   viele Pläne in einem Betreiberschritt freigeben, damit ein externer Ablauf (zum Beispiel
   die Pipeline eines Anwenderprojekts) Assets regelmäßig nachführen kann. 6b ist
   vorgezogen, der Rest beginnt nach der Abnahme in Schritt 5. Abgleichlogik, Quellformate, Feldzuordnung und Zeitplan bleiben im
   Anwenderprojekt ([Produktgrenze](docs/project-boundaries.md)).
   - [x] Betreiberentscheidungen (25.12.2026): Sammelfreigabe statt automatischer Freigabe –
     die Freigabe je Plan bleibt, Automatik gibt weiterhin nie selbst frei; Ablaufzeit im
     Stapelbetrieb einstellbar; Einordnung als Schritt 6.
   - [ ] Entwurf mit Testsystem-Befund und offenen Entscheidungen (siehe AGENTS.md
     „Keine Arbeit umsonst“).
   - [ ] 6a Ausführen per Kommandozeile: ein lokal freigegebener Plan (Ticket, Asset,
     Verknüpfung) wird mit denselben Prüfungen ausgeführt wie über das MCP-Werkzeug
     (Plansperre, Zielsperre, frische Prüfung, Pending vor dem Request, Rückprüfung, Quittung).
   - [x] 6b Sammelfreigabe im lokalen Helfer: alle offenen Pläne des aktiven Profils
     vollständig anzeigen und mit einer ausdrücklichen Bestätigung freigeben; je Plan entsteht
     weiter eine eigene, an Plan-ID und SHA-256 gebundene Freigabe. Obergrenze je Lauf, keine
     MCP-/HTTP-Freigabe. Implementiert und synthetisch getestet
     ([Bedienung](docs/writer-package.md#mehrere-vorschläge-gemeinsam-freigeben)).
   - [x] 6b live auf dem Testsystem (25.12.2026): 19 Assets und 14 Verknüpfungen in zwei Gruppen
     ([Nachweis](docs/integration-validation.md#bestandsübernahme-teil-1-und-sammelfreigabe-live-25122026-unveröffentlicht)).
   - [ ] 6c Stapel-Vorbereitung: mehrere Assets (anlegen und ändern) aus einer lokalen
     Eingabedatei vorbereiten, auf dem [quellenneutralen Assetpfad](docs/source-neutrality.md),
     nicht auf dem Legacy-Intake.
   - [ ] Ablaufzeit der Pläne im Stapelbetrieb durch den Betreiber einstellbar; Standard
     (15 Minuten) unverändert, die Prüfung gegen den aktuellen Stand beim Ausführen bleibt.
   - [ ] Live-Test auf dem Testsystem und Abnahme.

Arbeitsweise:

- Live-Schreibtests auf dem Testsystem sind Teil jedes Schritts (siehe AGENTS.md
  „Schreiben auf dem Testsystem“); Freigabe je Plan bleibt beim Betreiber.
- Verpackung, Installer, Profile und Diagnose nur noch, wenn sie einen Schritt oben
  blockieren. Weitere Lesefunktionen nur, wenn ein Schreibschritt sie braucht.
- Ein Release je fertiger Funktion statt je Teilschritt; Qualitätsgrenze (Tests,
  Coverage, Review) unverändert.

## Linux-Betreiberabnahme L2 (19.12.2026)

- [x] Native Erstinstallation v0.37.0 ohne Dev-Paket auf eigener Ubuntu-24.04-VM,
  `check-setup --live`, echte STDIO-Discovery (47 Werkzeuge), Lesewerkzeuge live und eine
  freigegebene Ticketanlage über `kix-write approve`;
  [Nachweis](docs/integration-validation.md#linux-betreiberabnahme-l2-19122026).
- [x] Doku-Befunde in die [native Einrichtung](docs/native-installation.md) übernommen.
- [ ] L3: Abruf aus einem realen MCP-Client unter Linux.
- [ ] E1 `asset_links` live und Positivfall Ticket–Asset-Verknüpfung (Testsystem hat
  derzeit keine Verknüpfungen).

## Einfachere lokale Freigabe und Asset-Beziehungen E1 0.37 (17.12.2026)

- [x] Helfer findet offene Ticket- und Asset-Vorschläge des aktiven Profils selbst;
  Enter = Vorschlag prüfen/freigeben, Auswahl per Nummer statt Bereich und Plan-ID.
  Tippfehler im Menü beenden den Helfer nicht mehr. Freigabegrenze unverändert:
  vollständige Anzeige, SHA-256, ausdrückliches **ja**, erneute Prüfung unter Plansperre.
  Bedienung im [Writer-Paket](docs/writer-package.md#6-selbst-prüfen-und-freigeben).
- [ ] Praktische Abnahme mit Claude Desktop und dem installierten Helfer.
- [x] Opt-in-Modul `asset_links` mit `kix_list_asset_relations` (E1, siehe Abschnitt E);
  nicht im Default und nicht im Desktop-Paket. Core47 Werkzeuge, gemeinsames Paket44.
- [x] Live-Testnachweis vom 17.12.2026 im
  [Integrationsnachweis](docs/integration-validation.md#live-test-auf-dem-betreiber-testsystem-17122026).

## Verständlicher Ersteinstieg 0.36

- [x] [Einrichtungscheck](docs/native-installation.md#erster-einrichtungscheck) für
  lokales Profil und STDIO, optionalen Lesetest und redigierte HTTP-Hinweise.
- [x] [v0.36.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.36.0)
  veröffentlicht. Ubuntu-/macOS-CI und Testumfang sind im
  [Integrationsnachweis](docs/integration-validation.md#nativer-einrichtungscheck-036) dokumentiert.
- [ ] Ersten erfolgreichen Objektabruf mit einem realen Linux-MCP-Client abnehmen.

## Gemeinsames CMDB-Profil 0.35

- [x] Optionales gemeinsames [CMDB-Profil](docs/cmdb-profile.md) für Desktop und
  nativen STDIO-Betrieb mit lokaler Profilprüfung und getrennten Freigaben.
- [x] [v0.35.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.35.0)
  veröffentlicht. Ubuntu-/macOS-CI und Umfang sind im
  [Integrationsnachweis](docs/integration-validation.md#gemeinsames-cmdb-profil-035) dokumentiert.
- [ ] Native Betreiberabnahme mit realem Linux-MCP-Client und geeignetem KIX-Ziel.

## Gezielte Assetnummer-Identifikation0.34 (06.12.2026)

- [x] `kix_identify_asset_by_number` mit verpflichtendem striktem String und einfacher
  MCP-Typdefinition ergänzen; vorhandene Identifikationslogik, lokale Gates und Limits nutzen.
- [x] Kombinierten Aufruf kompatibel erhalten; keine Nummernkonvertierung oder neuen API-Routen.
  Core47 Werkzeuge, gemeinsames Paket44, Legacy-Writer unverändert13.
- [x] Gesamtabnahme:1.539 Tests/100% Statement-/Branch-Coverage, Ruff, Format,
  Core-/Adapterbuild, Distributionsgrenze, MCPB und native installierte Core-Runtime
  mit echtem STDIO erfolgreich. Review ohne offenen Befund; zwei bekannte Authlib-Warnungen.
  Veröffentlicht als [v0.34.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.34.0),
  Commit `7eabcb7`; [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47688369417)
  und [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47688372300)
  auf Ubuntu/macOS erfolgreich. Releasepaket aus macOS-Tag-CI.
- [x] Gezielte Assetnummer-Identifikation mit `kix_identify_asset_by_number` in
  Claude Desktop mit v0.34.0 praktisch bestätigt. Der Nachweis gilt für den
  getesteten Aufruf in diesem Client.

## Einrichtung und Lesefehler0.33.1 (06.12.2026)

- [x] Geleerte optionale JSON-Leserfelder im gemeinsamen Paket entsprechen deaktivierten
  Standardwerten; ungültige nicht leere Eingaben bleiben gesperrt.
- [x] Asset-Lesewerkzeuge verwenden redigierte Lesefehler statt Schreibfreigabehinweisen.
  Unterschiedliche Feldformate und exklusiven Betreiberprofilmodus dokumentiert.
- [ ] Clientseitige Übertragung rein numerischer Assetnummern als String untersuchen;
  strikten Stringvertrag und führende Nullen erhalten. Gezielter Nummernaufruf ab0.34;
  allgemeine interne Clientursache weiterhin nicht bewiesen.
- [x] Abschluss0.33.1:1.527 synthetische Tests/100% Statement-/Branch-Coverage,
  Ruff, Builds, Distributionsgrenze, installierter Core, STDIO/CLI und MCPB erfolgreich;
  unabhängiges Review ohne offenen Befund. Zwei bekannte Authlib-Warnungen.
  Commit `439bd4c`; [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47685095370)
  und [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47685097371)
  auf Ubuntu/macOS erfolgreich. [Release v0.33.1](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.33.1)
  mit macOS-Tag-CI-Paket; keine zusätzlichen Live-KIX-Tests für diese Korrektur.

## Nächste Entwicklungsphase: macOS, Linux und CMDB (03.12.2026)

Verbindliches Zugänglichkeitsziel: Das Projekt soll unter **macOS und Linux**
installierbar und bedienbar sein. Fachfunktionen dürfen keinen macOS-Paketdialog oder
Launcher voraussetzen. Unterschiedliche Komfortzugänge sind möglich; ihre tatsächlichen
Nachweise bleiben getrennt. Dies ist ein Ziel, kein bereits vollständiger Supportnachweis.

- [x] Auswirkungen auf die Entwicklungsreihenfolge geprüft: A–G bleiben fachlich erhalten;
  der native Linux-Einstieg wird vor A+B dokumentiert und praktisch abgesichert.
- [x] Linux-Einstieg: [native Anleitung](docs/native-installation.md) für Python 3.13/uv, Installation ohne
  Entwicklungsabhängigkeiten, private Konfiguration, absolute Startpfade/Arbeitsverzeichnis,
  generischen STDIO-Client, Modulauswahl, Diagnose, Updates und unabhängige Freigabe-CLI.
  Einstieg aus README und Installationsanleitung verlinken.
- [x] Native Erstinstallation und STDIO-Discovery/Tool-Aufrufe auf Linux nachweisen
  (L2 am 19.12.2026, realer Client L3 offen);
  lokale Diagnose ohne KIX und synthetische CLI-Freigaben einschließen.
  Ubuntu-CI, native Erstinstallation, GUI-Integration und Live-KIX separat ausweisen.
- [x] **A – CMDB-Struktur entdecken (0.31 implementiert):** Klassen und Deployment-/Incident-
  Statuskataloge lesen; Schema-Erkundung getrennt von der Freigabe konkreter Attributwerte
  steuern. Neue API-Nutzung zuerst belegen.
- [x] **B – Vorschläge vollständig prüfen (0.31 implementiert):** gemeinsame strukturierte Befunde
  zu Pflichtwerten, ungültigen Werten, nicht unterstützten Feldern, Policy-Blockaden und
  unveränderten Angaben; bestehende Validierung und Freigabekette wiederverwenden.
- [x] A+B lokal: 1.405 synthetische Tests/100% Coverage, Ruff, beide Builds,
  isolierte Core-Runtime ohne Dev-Paket und echtes MCPB-/STDIO geprüft. Ein Reviewbefund
  zur Maskierung von Konfigurationsfehlern behoben und nachgeprüft; kein Live-KIX.
- [x] A+B veröffentlicht als [v0.31.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.31.0),
  Commit `4d8ee0e`; [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47149339180)
  und [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47150204702)
  Ubuntu/macOS erfolgreich, einschließlich installierter Core-Runtime ohne Dev-Paket,
  echter STDIO-Aufrufe und unabhängiger synthetischer CLI-Freigabe. Betreiber-/GUI-/Live-
  Nachweise bleiben separat offen; [Integrationsnachweis](docs/integration-validation.md).
- [x] **C – Asset-Identifikation verbessern (0.32 implementiert):** belegte Suche nach lokal
  erlaubten Identifikatoren, sichtbare Kandidaten und ausdrückliche Mehrdeutigkeit.
- [x] C lokal:1.454 synthetische Tests/100% Coverage, Ruff, Builds, Distributionsgrenze,
  isolierte Core-Runtime mit echtem STDIO-Aufruf und MCPB erfolgreich. Unabhängiges Review
  ohne Produktionsbefund; benannte zusätzliche Grenzfälle abgesichert. Kein Live-KIX.
- [x] C veröffentlicht als [v0.32.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.32.0),
  Commit `60d9008`; [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47166513295)
  und [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47167055954)
  Ubuntu/macOS erfolgreich, einschließlich installierter Core-Runtime und echter
  synthetischer STDIO-Identifikation. Betreiber-/GUI-/Live-KIX-Nachweise separat offen.
- [x] **D1 – einzelne GeneralCatalog-Auswahlfelder (0.33 implementiert):** getrennte
  Reader-/Writer-Profile, typisierte IDs, gebundene Vorschau, Bestandserhalt und frische
  Katalogprüfung vor POST/Rückprüfung. Keine automatische Leerung oder Reparatur.
- [x] D1 lokal:1.522 Tests/100% Coverage, Ruff, beide Builds, Distributionsgrenze,
  MCPB und installierte Core-Runtime ohne Dev-Paket erfolgreich. Statisches Review
  und Korrekturprüfung ohne offenen Befund; keine Live-KIX-/GUI-Abnahme.
- [x] D1 veröffentlicht als [v0.33.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.33.0),
  Commit `dc8ae54`; [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183120973)
  und [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183930165)
  Ubuntu/macOS erfolgreich, einschließlich installiertem Core, STDIO-Auswahlablauf und
  separater synthetischer CLI-Freigabe. Betreiber-/GUI-/Live-Prüfungen separat offen.
- [ ] **D – weitere Attributtypen (teilweise umgesetzt):** Auswahlfelder, Referenzen und wiederholte
  Gruppen weiter schrittweise mit Bestandserhaltung und Rückprüfung unterstützen; D1 ist abgeschlossen.
  - [x] **D2a (implementiert, opt-in; Release ausstehend):** einzelne `Contact`-Attribute lesend als
    gespeicherte Kontakt-ID über eigenes leeres Profil `KIX_ASSET_CONTACT_FIELDS`; keine neue
    Route, keine Namensauflösung, kein Writer. [Entwurf](docs/superpowers/specs/2026-12-17-asset-contact-references-design.md),
    [Plan](docs/superpowers/plans/2026-12-17-asset-contact-references.md). Kein Live-Nachweis.
  - [ ] **D2b (verdrahtet und live getestet 19.12.2026; Entwurf vom 17.12.2026):** Kontaktreferenzen
    schreiben (CountMax 1 bis 25, mehrwertig als vollständige Liste) über
    `KIX_WRITE_ASSET_CONTACT_FIELDS` mit expliziten `contact_ids`, frischer
    GET /contacts/{id}-Prüfung (ID/ValidID) vor POST, `contact_guard` und Rückprüfung.
    [Entwurf](docs/superpowers/specs/2026-12-17-asset-contact-writes-design.md),
    [Plan](docs/superpowers/plans/2026-12-17-asset-contact-writes.md). Verdrahtet an allen fünf
    Stellen (Validierung, Vorbereitung und Ausführung für Anlage/Update). Quelltextbefund:
    Versions-Update validiert Contact-Werte im Backend nicht. Organisation hat kein
    Backend-ValidateValue. Kein Live-Nachweis.
- [ ] **E – Asset-Beziehungen lesen (vorgeschlagen):** Typen, fachliche Richtung und
  zulässige Objektpaare erschließen; Zielrechte separat prüfen.
  - [x] **E1 (0.37, opt-in):** Modul `asset_links` mit
    `kix_list_asset_relations` für bestehende ConfigItem–ConfigItem-Links, technische
    Richtung und unveränderter Typname; [Entwurf](docs/superpowers/specs/2026-12-17-asset-relations-design.md),
    [Plan](docs/superpowers/plans/2026-12-17-asset-relations.md). Neu belegt: Linksuche kann
    `link_object` ergänzen, /links/types kann `link_type` ergänzen.
  - [ ] E1 live (17.12.2026): Modul-Gating und Argumentprüfung per echtem STDIO bestätigt;
    Linkauflösung, Filterwirkung, offset > 0, 404-Pfad und `link_object`-Nebenwirkung noch
    nicht live geprüft (Blocker: Proxy bei `trust_env=False`, HTTP 401 mit veralteter
    Leserkonfiguration). Offene Entscheidung zu einer standardmäßig abgeschalteten
    Proxy-Option; [Nachweis](docs/integration-validation.md#live-test-auf-dem-betreiber-testsystem-17122026).
  - [ ] **E2:** Linktypen/Richtungsnamen und zulässige Paare nur mit eigenem Gate und
    Betreiberprüfung der belegten INSERT-Nebenwirkung von GET /links/types.
- [ ] **F – Asset-Beziehungen schreiben (vorgeschlagen, nach E):** eigener deaktivierter
  Vorschau-/Freigabeablauf mit Bindung von Quelle, Ziel, Typ und Richtung.
- [ ] **G – Änderungsherkunft über MCP (vorgeschlagen):** vorhandenes neutrales Modell in
  normale Vorschläge integrieren; Speicherung in KIX gesondert entscheiden.
- [ ] Abnahme für A–G auf macOS und Linux: Installation ohne Dev-Paket, echte
  STDIO-Discovery/Tool-Aufrufe und bei Schreibfunktionen unabhängige CLI-Freigabe.
  Tests synthetisch; Entwicklungsauftrag erlaubt keine Live-Geschäftsschreiboperationen.
- [ ] Linux-Workbench als separates Komfortpaket bewerten: plattformgerechte Pfade und
  Launcher. Bestehende private Ablagen, Plan-Digests, Freigaben und Pending-Bindungen nicht
  still verschieben oder verändern. Keine Voraussetzung für A+B und noch kein Portierungsauftrag.

Reihenfolge: Linux-Einstieg → A+B → C/D nach Testbedarf; E vor F; G unabhängig.
Quellenadapter bleiben außerhalb des Produktkerns. Der Testfall bestimmt fehlende
KIX-Fähigkeiten, nicht die Quellenarchitektur des Servers.

## Aktuelle Produktreihenfolge nach 0.22

Maßgeblich: [Produktgrenze](docs/project-boundaries.md). Ältere anwendungsbezogene Abschnitte
sind historische Nachweise, keine Pflicht zur Integration externer Projekte.

- [x] 0.23: Produktgrenze und neutrale Infrastruktur aus Ticket/Seed extrahieren.
  v0.23.0 vor der Historienbereinigung veröffentlicht;1091 Tests/100% Coverage, main-/Tag-CI Ubuntu/macOS grün.
- [x] 0.24: Neutrale optionale Provenienz, Legacy-Digests erhalten, YAML-Beispiel separat.
- [x] Abschluss0.24:1116 Tests/100% Coverage, Review ohne Befund, beide Builds erfolgreich.
  v0.24.0 vor der Historienbereinigung veröffentlicht; main-/Tag-CI Ubuntu/macOS samt Paket-/Runtimeprüfung grün.
- [x] 0.25:15 feste Module, explizite Prozessauswahl/lazy Toolimporte, Default39 kompatibel.
- [x] Abschluss0.25:1156 Tests/100% Coverage, Review ohne Befund, beide Builds erfolgreich.
  v0.25.0 vor der Historienbereinigung veröffentlicht; main-/Tag-CI Ubuntu/macOS samt Paket-/Runtimechecks grün.
- [x] 0.26: Private Recherchekontexte ohne Konfigurationsfallback, Prozessbindung/Write-Sperre.
  Synthetische Kundenbeziehungen/403/401 und gleiche IDs getrennt geprüft; keine echte KIX-Tenantgarantie.
- [x] Abschluss0.26:1202 Tests/100% Coverage, Review ohne Befund, beide Builds erfolgreich.
  v0.26.0 vor der Historienbereinigung veröffentlicht; main-/Tag-CI Ubuntu/macOS inklusive Runtimekontext grün.
- [ ] Echte Kundenkonten-/KIX-Sichtbarkeiten und schreibfähige Kontexte separat prüfen.
- [x] 0.27: Lokales MCPB-Recherchepaket mit GUI-Feldern und prozessgebundenem Speicherleser.
  Kein Checkout/JSON-Edit nötig; keine zusätzliche Passwortdatei, Business-Writes gesperrt.
- [x] Abschluss 0.27.1: 1220 Tests / 100% Coverage; beide Builds, unabhängiges Review,
  Paket-/Runtime-/STDIO-Checks grün. v0.27.0 (historical-commit) am Schemadatei-Hash gescheitert;
  korrigiertes v0.27.1 (historical-commit) ohne Tag-Umschreibung veröffentlicht.
  [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions) und
  [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions) Ubuntu/macOS grün.
  [Installationspaket mit Prüfsumme](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases)
  aus geprüftem macOS-Tag-Artefakt veröffentlicht.
- [x] Architektur und Umsetzungsplan für 0.28: eigenes Writer-Paket ohne doppelte Tools,
  gemeinsamer privater Speicher, gebundene Profile und unabhängiger Offline-Prüfhelfer.
  [Bedienentwurf](docs/writer-workbench-design.md); Architekturgrundlage der Umsetzung.
- [x] 0.28: Writer-Paket, versiegeltes Profil, dauerhafte gemeinsame Ablage, lokale Planbindung
  und unabhängiger Terminalhelfer implementiert; keine neuen KIX-Geschäftsoperationen.
- [x] 0.28.0 veröffentlicht: Commit `historical-commit`, main-/Tag-CI auf Linux und macOS grün;
  [beide Pakete samt Prüfsummen](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases)
  aus dem geprüften macOS-Tag-Artefakt bereitgestellt.
- [x] 0.30: gemeinsames Paket mit vollständiger Hostdialog-Einrichtung, optionalem
  getrenntem Writer, operationenspezifischer Prüfung und review-only Freigabehelfer.
- [x] 0.30.0 veröffentlicht: Commit `historical-commit`, main-/Tag-CI Linux/macOS erfolgreich;
  [ein gemeinsames MCPB samt Prüfsumme](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases).
- [x] 0.29: lokaler begründeter Abschluss ausstehender Notizen ohne Artikel-ID;
  Journal erhalten, alter Plan dauerhaft gesperrt, keine KIX-Schreiboperation.
  Commit `historical-commit`, main-/Tag-CI auf Linux/macOS erfolgreich;
  [0.29.0 samt beiden Paketen veröffentlicht](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases).
- [x] Direkter Doku-Einstieg für Altinstallation, Paket und Writer; bestehende Konfiguration gezielt sichern.
- [ ] Entwickler-Toolkit: neutraler gezielter Import-/Exportvertrag und weitere Testdatenprofile.
  Entwurf: docs/developer-toolkit.md; bestehendes Ticket-Seed bleibt gesondert nutzbar.
- [ ] Optionaler Remote-Konnektor mit eigenem Auth-/Freigabe-/Betriebskonzept.

Monitoring, Deployment, Dateisystemsammlung, ERP, Audit und Kali liefern mögliche Szenarien;
ihre Implementierung erfolgt außerhalb des Serverkerns.

## 0.1 – Lokales Fundament

- [x] Python 3.13, uv-Lockfile, src-Layout und getrennte Paketgrenzen.
- [x] FastMCP mit STDIO und lokaler Diagnose.
- [x] Unit-, MCP- und STDIO-Tests, Ruff und CI-Workflow.
- [x] Öffentliche API-Quellen und Unsicherheiten dokumentiert.

## 0.2 – Lesender Ticketzugriff

- [x] Lazy .env-/Umgebungskonfiguration, HTTPS-Validierung und Secret-Redaktion.
- [x] HTTPX mit TLS-Verifikation, Timeouts, Größenbegrenzung und sicheren Fehlern.
- [x] Getrennte Agent-Authentifizierung; eigene Session pro Aufruf mit best-effort Logout.
- [x] kix_list_tickets und kix_get_ticket mit validierten Parametern und kleinen Ausgaben.
- [x] Synthetische Verträge für Auth, Ticket-Lesen und Fehler-/Rechtepfade.
- [x] Tests von MCP-Aufrufen, Session-Cleanup und Diagnose ohne Netzverbindung.
- [x] Zielversions-/Editionsnachweise in docs/compatibility.md explizit gegenübergestellt.
- [ ] KIX Start und Pro unabhängig vergleichen; öffentliche Verträge sind kein Editionsnachweis.
- [x] Erster Push und GitHub Actions für historical-commit: Linux-/macOS-Jobs erfolgreich.

## 0.3 – Tickets recherchieren und Kommunikation lesen

- [x] kix_search_tickets: Titel/Ticketnummer, Queue-/Statusnamen oder IDs, begrenzte Seiten.
- [x] Suchbedingungen vor Pagination, feste Sortierung, keine frei übergebenen Filter.
- [x] Backend-Anzeigenamen in Liste, Suche und Einzelabruf; bei Bedarf gezielter Einzelabruf.
- [x] Objektqualifizierte API-Feldauswahl korrigiert und gegen 18.38.0.0 geprüft.
- [x] kix_list_ticket_articles: Datum, Betreff, Absender/Empfänger und Klartext, keine Anhänge.
- [x] HTML-Konvertierung ohne externe Abrufe, Zeichenbudgets und sichtbare Trunkierung.
## 0.4 – Änderungen nachvollziehen

- [x] Belegter Historien-Endpunkt, protokollierte Ereignisse und Bearbeiter-IDs/optionale Logins.
- [x] Gemeinsame Zeitleiste mit Kommunikation, begrenzten Folgeabfragen und Quellenfortsetzung.
- [x] Getrennte Hinweise für Pagination, Inhaltskürzung, fehlende Namen und unbekannte Zeitzone.
- [x] Synthetische API-/MCP-/STDIO-Prüfungen einschließlich ungleicher Quellenlängen.
## 0.5 – Gezielte Ticket-Recherche

- [x] Exakte Ticketnummer als String, kombinierbar mit bisherigen Filtern.
- [x] Erstellungs-/letzter Änderungszeitraum in KIX-Serverzeit, inklusive Start/exklusives Ende.
- [x] Aktueller Besitzer und Verantwortlicher getrennt nach Login oder ID.
- [x] Einzelabruf ergänzt um Zuordnungen, Typ, Sperre und Created/Changed; null bei Abwesenheit.
## 0.6 – Kontrollierte synthetische Testdaten

- [x] Separates kix-seed-CLI mit deterministischer Offline-Vorschau, ohne Netzwerk.
- [x] Strikte synthetische Payloads, Ziel-/Digestbindung, getrennte Schreibkonfiguration.
- [x] Begrenzter Writer mit genau einem belegten Geschäfts-POST-Vertrag.
- [x] Dauerhaftes Pending-Journal, lesender Abgleich und keine blinden POST-Wiederholungen.
- [x] Private lokale Dateien, Symlink-Abweisung und lokaler exklusiver Lauf-Lock.
- [x] Mock-/CLI-Tests; keine neuen schreibenden MCP-Tools.
- [x] Unabhängiger Review einschließlich korrigierter strikter Artikelprüfung;
  291 Tests mit 100 % Coverage, Ruff/Format/Paketbau erfolgreich.
## 0.7 – Kontrollierte Ticketanlage über MCP

- [x] Lokale Vorschau mit Titel, Klartextnotiz und geprüften Zuordnungen.
- [x] Standardmäßig deaktiviert, eigener Zugang und lokale ID-Freigabelisten.
- [x] Unabhängiges lokales show/approve, gebundener 15-Minuten-Plan.
- [x] Einmalige Anlage mit strengem GET-Nachweis und dauerhaftem Pending bei Unsicherheit.
- [x] Gemeinsamer fester API-Vertrag für Seed-CLI und neue MCP-Funktion.
- [x] 321 Tests mit 100 % Coverage, unabhängige Nachprüfung, Ruff und Paketbau erfolgreich.
- [x] 0.7 committed/gepusht mit v0.7.0; GitHub-CI auf Linux/macOS erfolgreich.

## 0.8 – Interne Notizen an bestehenden Tickets

- [x] Zielgebundene Vorschau mit Ticketnummer/Titel, geprüften Zuordnungen und Änderungszeit.
- [x] Eigener standardmäßig deaktivierter Notizschalter, unabhängige lokale Planfreigabe.
- [x] Einmaliges Append mit frischer Zielprüfung und strikter Artikel-ID-/Klartextprüfung.
- [x] Operationsgetrennte Pläne; bestehende 0.7-Proposal-Digests bleiben kompatibel.
- [x] 358 Tests, 100 % Coverage, unabhängige Nachprüfung, STDIO/Ruff/Build und Dokumentation.
- [x] 0.8 committed/gepusht mit v0.8.0; GitHub-CI auf Linux/macOS erfolgreich.

## 0.9 – Gezielte Statusänderungen

- [x] Zielgebundene Vorschau und unabhängige lokale Freigabe mit separatem Opt-in.
- [x] Nur StateID-PATCH, keine Wartestatus; mögliche Entsperrung beim Schließen sichtbar.
- [x] Frische Ticket-/Statusprüfung, persistentes Pending und Rückprüfung.
- [x] Lokale Zielsperre über Statuspläne hinweg; keine automatische Wiederholung.
- [x] 423 Tests, 100 % Coverage, unabhängige Nachprüfung, Ruff/STDIO/Build erfolgreich.
## 0.10 – Lesende Assets

- [x] Asset-Liste, validierte Suche und Einzelabruf mit vorhandener Leser-Session.
- [x] Kleine Projektion mit Backend-Namen, aktuelle Statusfilter, feste ID-Sortierung.
- [x] Keine klassenspezifischen Rohdaten, Versionsinhalte, Bilder oder Schreiboperationen.
- [x] 482 Tests, 100 % Coverage, unabhängige Nachprüfung, Ruff/STDIO/Build erfolgreich.
## 0.11 – Asset-Details und kontrolliertes Schreiben

- [x] Explizite Feldprofile, begrenzte Schema-/Attributausgabe ohne Defaults/Rohdaten.
- [x] Anlage und gezielte Änderungen mit eigener Vorschau und lokaler Einzelfreigabe.
- [x] Unterstützte Daten erhalten, komplexe Daten und implizite Migrationen blockieren.
- [x] Frische Ziel-/Schema-/Freigabeprüfung, Pending-Zielsperren und strenge Rückprüfung.
- [x] 609 Tests, 100 % Coverage, unabhängige Nachprüfung, Ruff/STDIO/Build erfolgreich.
- [x] 0.11.0 als historical-commit auf main und Tag veröffentlicht; CI auf Ubuntu/macOS grün.
## 0.12 – Kontakte lesen und Ticketzuordnung

- [x] Kontaktliste, Vor-/Nachnamensuche und Einzelabruf, minimale Projektion.
- [x] E-Mail nur mit lokalem und aufrufbezogenem Opt-in; keine weiteren Personendatenfelder.
- [x] Synthetische Unit-/MCP-/STDIO-Prüfungen, feste ID-/Fehler-/Paginationgrenzen.
- [x] 673 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Nachprüfung.
- [x] Veröffentlichung als 0.12.0 mit Commit/Push/CI ausdrücklich beauftragt.

## 0.13 – Organisationen lesen und Kontaktmitgliedschaften

- [x] Minimale Organisationsliste, Name/Nummer-Suche und gebundener Einzelabruf.
- [x] Primärzuordnung getrennt von begrenzter Auflösung weiterer Kontaktmitgliedschaften.
- [x] Keine automatische Ticket-/Asset-/Kontakt-/Hierarchieexpansion oder Geschäfts-Writes.
- [x] 724 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Nachprüfung.
- [ ] Positiver Organisationsabruf am Ticket erst bei geeignetem bereits zugewiesenem Testticket.
- [x] Veröffentlichung als 0.13.0 mit Commit/Push/CI ausdrücklich beauftragt.

## 0.14 – Ticket–Asset-Verknüpfungen lesen

- [x] Beidseitige, feste Linksuche mit Quellenbindung und minimaler Projektion.
- [x] Ausgangsobjekt und Ziele separat prüfen; begrenzte Seiten und keine Link-Writes.
- [x] 760 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build, unabhängige Nachprüfung.
- [x] Lokaler Commit für 0.14 ausdrücklich beauftragt.
- [x] 0.14.0 als historical-commit veröffentlicht; main und Tag, Ubuntu/macOS-CI erfolgreich.

## 0.15 – FAQ und dauerhafter Veröffentlichungsablauf

- [x] Dauerfreigabe für geprüfte Entwicklungsschritte: Doku, Commit, Push und CI selbständig.
- [x] 0.14-Veröffentlichungsrückstand mit Commit/Tag und tatsächlichen CI-Links korrigiert.
- [x] FAQ-Liste, Titel-/Nummernsuche, begrenzter Klartext aus Field1–3.
- [x] Bekannter Legacy-Nummern-UPDATE bei FAQ-GET belegt; vor Auth/Netzwerk deaktiviert.
- [x] 801 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Nachprüfung.
- [x] 0.15.0 als historical-commit automatisch veröffentlicht; main-/Tag-CI Ubuntu/macOS grün.
  Tatsächliche CI-Links im Integrationsnachweis nachgetragen.
- [x] Konkrete Freigabe erhalten; FAQ-Liste und negative Titelsuche temporär aktiviert ausgeführt.
- [x] Nach Rechtekorrektur FAQ-Liste und negative Titelsuche über STDIO erfolgreich,
  jeweils leere Seite passend zu 0 Artikeln. Dauerhafte Aktivierung bleibt aus.
## 0.16 – FAQ-Kategorien und autonom fortgesetzte Recherche

- [x] Begrenzte Kategorienliste und gebundener Einzelabruf mit minimaler Metadatenprojektion.
- [x] Unabhängig vom Artikel-Gate, keine Includes/Artikel-/Schreiboperationen.
- [x] Synthetische Prüfungen und unabhängige Nachprüfung ohne offene Befunde.
- [x] 824 Tests, 100 % Statement-/Branch-Coverage, Ruff und Build erfolgreich.
- [x] 0.16.0 als historical-commit automatisch veröffentlicht; main-/Tag-CI Ubuntu/macOS grün.
  Tatsächliche CI-Links im Integrationsnachweis nachgetragen.
## 0.17 – verbundene Verbindungs-/Zugriffsdiagnose

- [x] Ein Sessionlauf, fünf ID-Proben, keine Inhalte/Secrets oder neue KIX-Routen.
- [x] Strukturierte Teil-/Konfigurations-/Netzfehler, Sessionverlust und kooperatives Budget.
- [x] FAQ-Artikel, ungebundene Links und Detail-/Schreibtests ausgeschlossen.
- [x] 846 Tests, 100 % Coverage, Ruff/Build und unabhängige Nachprüfung erfolgreich.
- [x] 0.17.0 als historical-commit veröffentlicht; main-/Tag-CI Ubuntu/macOS grün.

## 0.18 – Ticket-Kundenkontextsuche, im selben Arbeitslauf fortgesetzt

- [x] Ticketsuche nach aktueller ContactID und OrganisationID, mit bisherigen Filtern kombinierbar.
- [x] Keine Kontaktprimärorganisation als Ticketorganisation erfinden; keine neuen Schreibwege.
- [ ] Positiver Organisationsfilter benötigt bereits entsprechend zugeordnetes Testticket.
- [x] 870 Tests, 100 % Statement-/Branch-Coverage, Ruff und Build erfolgreich.
- [x] Unabhängige Nachprüfung ohne offene Befunde.
- [x] v0.18.0 als historical-commit veröffentlicht; main-/Tag-CI auf Ubuntu/macOS erfolgreich.
  Tatsächliche CI-Links im Integrationsnachweis ergänzt.

## 0.19 – Ticketartikel-Anhangsmetadaten

- [x] Belegter API-Vertrag und Legacy-Migrationsnebenwirkung untersucht.
- [x] Metadatenliste ohne Downloads, eigener standardmäßig deaktivierter Schalter.
- [x] 900 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Prüfung.
- [x] v0.19.0 als historical-commit veröffentlicht; main-/Tag-CI Ubuntu/macOS erfolgreich.
  Tatsächliche Lauf-Links im Integrationsnachweis ergänzt.
## 0.19.1 – Lücken gezielt vor dem ersten Use-Case schließen

- [x] Anhangs-Client prüft Aktivierung erneut vor GET, auch nach Sessionaufbau.
- [x] Gemeinsame synthetische MCP-Abläufe über Tickets/Kontakte/Organisationen/Links/Assets.
- [x] Positive FAQ-Recherche mit Klartext/Trunkierung im isolierten Mock-Ablauf.
- [x] Pagination, getrennte Zuordnungen, fehlende Zielrechte und falsche IDs kombiniert geprüft.
- [x] Einsatzvorbereitung, priorisierte Lücken und ehrliche Kompatibilitätsmatrix dokumentiert.
- [x] 908 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Nachprüfung.
- [x] v0.19.1 als historical-commit veröffentlicht; main-/Tag-CI Ubuntu/macOS erfolgreich.
  Tatsächliche Lauf-Links im Integrationsnachweis ergänzt.
- [x] Erster Use-Case erfasst: audit → systemanalyse → Aufbau/Pflege der CMDB.
## 0.20 – Lokaler CMDB-Eingang und konkrete Skill-/Kali-Auswertung

- [x] Neuer normalisierter JSON-Vertrag und kix-cmdb inspect ohne KIX-/Netz-/Schreibzugriff.
- [x] G/A/O-Deklarationen, Quellenzeit/-referenz, Teil-/Fehlerstatus und Identitäten geprüft.
- [x] Struktur-/Größen-/Dateigrenzen, kontrollierte Fehler, keine Rohwerte in STDOUT.
- [x] Skill-Konflikte, Kali-Betriebsgrenze und fehlende Asset–Asset-/FAQ-/ITSM-Verträge dokumentiert.
- [x] 963 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Nachprüfung.
- [x] v0.20.0 als historical-commit veröffentlicht; main-/Tag-CI Ubuntu/macOS erfolgreich.
  Tatsächliche Lauf-Links im Integrationsnachweis ergänzt.
- [x] Ausgewählten Systemanalyse-Exportadapter und expliziten lesenden Bestandsabgleich in 0.21 entwickelt.
- [ ] Audit-/Kali-Adapter und automatische Bestandskandidatensuche separat entwickeln.
## 0.21 – Systemanalyse-Brücke und lesender Asset-Abgleich

- [x] Digestgebundener Offline-Export ausgewählter CI-YAML-Felder mit strukturiertem Review.
- [x] Explizites Binding an Manifest/API-Ziel/Asset-ID/Nummer/Klasse und lokale Lesefeldprofile.
- [x] Aktuelle Version/Klassendefinition/Metadaten erneut geprüft; keine automatische Migration.
- [x] Same/Unknown/NotProvided/FillCandidate/Conflict; keine Quellenwerte in STDOUT.
- [x] 1034 Tests, 100 % Statement-/Branch-Coverage, Ruff, Build und unabhängige Nachprüfung.
- [x] v0.21.0 als historical-commit veröffentlicht; main-/Tag-CI Ubuntu/macOS erfolgreich.
  Tatsächliche Lauf-Links im Integrationsnachweis ergänzt.
- [ ] Echter Skill-Quelllauf und Delta→bestehende Schreibvorschau als Folgeschritt; keine Ausführung freigegeben.

## 0.22 – CMDB-Deltas → Asset-Vorschau

- [x] Explizite Auswahl samt Manifest-/Binding-/Report-/Auswahldigests und Writer-Login.
- [x] Frischer Reader-/Writer-Abgleich, konservative Metadaten-/Data-/Schema-Bindung.
- [x] Provenienz im bestehenden Update-Plan, Legacy-Digests erhalten; keine neue Ausführung.
- [x] Mock-End-to-End samt Freigabe, genau einem POST, Rückprüfung/Replay und Manipulationsschutz.
- [x] 1080 Tests/100 % Coverage, unabhängiges Review ohne Befunde, Ruff/Build erfolgreich.
- [x] v0.22.0 als historical-commit veröffentlicht; main-/Tag-CI Ubuntu/macOS erfolgreich.
## Weitere Reihenfolge

1. Assets – 0.10 Basisrecherche live bestätigt, 0.11 Details und Schreibpilot live bestätigt.
2. Kontakte – 0.12 veröffentlicht und lesend live bestätigt.
3. Organisationen – 0.13 als historical-commit veröffentlicht, main/Tag-CI Ubuntu/macOS grün.

Konkreter Umfang und API-Verträge werden jeweils gesondert festgelegt.

## Später – getrennt zu beauftragen

- [ ] Teambezogene Einschränkung und weitere lesende Ressourcen nach Bedarf.
- [x] Größere deterministische Mock-Bestände: 1001 Tickets, 1001 Historieneinträge,
  241 Artikel und maximaler 20-Ticket-Seed mit Wiederaufnahme geprüft.
- [ ] Bei Bedarf Artikel-Volltextsuche und Anhänge gesondert entwickeln.
- [ ] Schreibende Tools nur mit Sicherheitskonzept und expliziter Freigabe (seit 19.12.2026 Schwerpunkt, siehe oben).
- [ ] Weitere MCP-Transporte nur nach eigener Authentifizierungs-/Expositionsanalyse.
- [x] Lizenzentscheidung am 30.11.2026: Apache-2.0; öffentliche Sichtbarkeit separat abschließen.

Keine zusätzlichen Geschäfts-Schreiboperationen oder produktiven Schreibversuche zur
Rechteprüfung. Bestehende freigegebene Schreibpfade bleiben lokal deaktiviert und pro
Live-Operation freizugeben; Session-Operationen erweitern diese Freigabe nicht. Aus Tests mit
synthetischen Antworten folgen weder bestätigte Live-Rechte noch universelle Editionskompatibilität.

## Öffentliche Freigabe vorbereiten (30.11.2026)

- [x] Arbeitgeberfreigabe vom Inhaber mitgeteilt; Apache-2.0 ausgewählt und eingebunden.
- [x] Git-Historie, Release-Dateien, CI-Artefakte/Protokolle geprüft; keine erkannten Secrets.
- [x] Aktuelle Dokumentation, Lizenzmetadaten und Lizenztext in gebauten Paketen geprüft.
- [x] Lokale Qualitätssuite: 1.356 Tests, 100% Coverage, Builds und MCPB-STDIO-Prüfung.
- [x] Lizenzcommit historical-commit und Patch-/Tagcommit historical-commit gepusht; main-/Tag-CI Ubuntu/macOS grün.
- [x] Bereinigungsumfang festgelegt und erreichbare Historie bereinigt.
- [x] Lizenzierter Release v0.30.1 mit geprüftem macOS-CI-Artefakt und SHA-256; README umgestellt.
- [x] Neues unabhängiges Repository öffentlich; privater Sicherheitsmeldeweg aktiviert.

Prüfumfang und Anleitung: [Veröffentlichung](docs/publication.md).
- [x] Lizenzierter Patch 0.30.1 lokal und in CI geprüft; Release-/CI-Nachweis dokumentiert.

## Bereinigung vor Public

- [x] Personen-/Betreiberangaben aus erreichbarer Historie und aktuellen Dateien entfernt.
- [x] Autoren, Committer und Tag-Ersteller neutralisiert; frischer Remote-Klon geprüft.
- [x] Alte Releases, Actions-Läufe und Artefakte entfernt; bereinigter Patch 0.30.2 bereitgestellt.
- [x] Neue main-/Tag-CI Ubuntu/macOS erfolgreich; 1.356 Tests, 100% Coverage.
- [x] Anbieterklärung abgeschlossen: keine Entfernung zugesagt; altes Repository bleibt privat.
- [x] Unabhängigen Repository-Umzug und anschließende Veröffentlichung ausdrücklich genehmigt.

## KIX-seitige Einrichtung dokumentieren

- [x] Eigener Einstiegsleitfaden für getrenntes Leser-/optional Writer-Konto und Rollenzuordnung.
- [x] Ressourcen-/Basisrechte, geerbte Nebenrechte und begrenzter Notizeinstieg quellengeprüft.
- [x] Direkt aus README, Wegweiser, Installation und Paketdialog erreichbar.
- [x] Leitfaden 7d38a82 und Rechtekorrektur 0ec8418 auf main; CI Ubuntu/macOS erfolgreich.
  Keine echte Rollenanlage oder Live-Rechteprüfung; Nachweis in docs/integration-validation.md.

## Veröffentlichungsumzug abgeschlossen (30.11.2026)

- [x] Alter Bestand unter Archivnamen weiterhin privat; keine Löschung behauptet.
- [x] Neuer unabhängiger Remote: nur bereinigter main und 31 Tags, kein Fork.
- [x] Alle 61 ursprünglichen Commitobjekte lokal abwesend, drei API-Proben ohne Treffer.
- [x] Release v0.30.2 mit unverändertem geprüftem MCPB wiederhergestellt.
- [x] Neue main-CI 46439523551 und Tag-CI 46439523759 auf Ubuntu/macOS erfolgreich.
- [x] Öffentliche Sichtbarkeit und private Sicherheitsmeldungen per API bestätigt.
- [x] Öffentliche Abrufe und Paket-Hash anonym geprüft; Alt-URLs/Archiv anonym HTTP 404.
- [x] Abschlusscommit `942b01b`, [CI 46440112458](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/46440112458)
  auf Ubuntu/macOS erfolgreich; öffentliche Gegenprüfung im Doku-Folgeeintrag festgehalten.

## Claude Directory und organisches Praxisfeedback (01.12.2026)

- [ ] Passenden offiziellen Veröffentlichungs-/Einreichungsweg für das vorhandene lokale
  `.mcpb`-Paket im Claude Directory prüfen und vorbereiten.
  Laut [offizieller Veröffentlichungsanleitung](https://claude.com/docs/directory/publish)
  (Stand 01.12.2026) werden direkte MCPB-/Desktop-Extension-Einreichungen nicht mehr
  angenommen; für lokale MCP-Server wird ein Plugin-Bundle genannt. Eignung, unterstützte
  Hosts, Paketierung und aktuelle Review-Anforderungen vor einer Einreichung prüfen.
  Vorhandenes lokales Paket als Ausgangspunkt erhalten; kein Remote-MCP-Umbau als
  Voraussetzung. Einreichungsunterlagen und erforderliche Paket-/Installationsnachweise
  vorbereiten; eine Annahme durch Anthropic ist offen.
- [ ] Organisch eingehendes Anwender- und Entwicklerfeedback sammeln und daraus bei
  Bedarf konkrete Verbesserungen ableiten. Kein künstliches Anwender-Marketing und
  keine erzwungene externe Rekrutierung; weitere Planung an tatsächlichen Erfahrungen
  ausrichten.
