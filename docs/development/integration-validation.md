# Integrationsprüfung

Öffentliche Fassung: konkrete Betreiberchroniken, Rollen-/Objektkennungen,
Zeitstempel und interne Infrastrukturangaben wurden entfernt, auch aus der
veröffentlichten Git-Historie. Private Originalnachweise werden nicht mitgeliefert.

## Aussagegrenzen

Automatisierte Prüfungen verwenden synthetische Daten und lokale HTTP-Mocks.
Discovery und echte STDIO-Starts prüfen die Client-/Paketgrenzen. Solche Prüfungen
beweisen keine universellen KIX-Rechte, Editionskompatibilität oder Nebenwirkungsfreiheit.
Begrenzte frühere Betreiberpiloten sind kein reproduzierbarer öffentlicher Live-Nachweis.

Aktuelle Test-/Build-Ergebnisse und verbleibende Veröffentlichungsgrenzen stehen
im Veröffentlichungsbericht, sofern dieser im jeweiligen Versionsstand vorhanden ist.
API-Verträge und öffentliche Quellen bleiben in kix-api-analysis.md dokumentiert.

## Bereinigter Patch 0.30.2

Lokale Wiederholungsprüfung nach der Historienbereinigung: locked Sync, Ruff check/format,
1.356 Tests mit 100% Statement-/Branch-Coverage, Core-/Beispiel-Build und Lizenz-/
Distributionsgrenzen erfolgreich. MCPB mit gepinntem offiziellem Schema und echtem
isoliertem STDIO-Start geprüft; kein KIX-Aufruf. Zwei bekannte Authlib-Abkündigungswarnungen.

Der geprüfte lokale MCPB-Hash lautet
`58d99ff9e63955fa6f68221b83f1c3147a6aefb64cdb8fe23934b19379fbbe27`.
Remote-Bereinigung, neue CI und Release werden getrennt nachgetragen.

### Bereinigter Remote-Stand

Patch-/Tagcommit `1ac256c7701652fff10ca32d3e861a379899bc48`,
main-CI (historischer privater Vorgänger, Lauf 46376961271) und
Tag-CI (historischer privater Vorgänger, Lauf 46377132162)
auf Ubuntu/macOS erfolgreich. Das macOS-CI-Artefakt entspricht dem lokal geprüften Hash.
122 Dateien aus MCPB/enthaltenem Wheel zusätzlich auf die definierten privaten Kennungen
geprüft, kein Befund; zusätzlicher Secret-Scan ohne Befund.

[Release 0.30.2](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.30.2)
ist der bereinigte Ersatz für zurückgezogene Downloads. Zu diesem damaligen Prüfschritt
erfolgte noch kein öffentlicher Sichtbarkeitswechsel. Der Altobjekt-Befund betraf den
privaten Vorgänger; der spätere unabhängige Umzug ist unten dokumentiert.

## KIX-seitige Einrichtungsanleitung

Eigener Leitfaden für Lesekonto, optionales Schreibkonto, automatische Basisrolle und
getrennte Recherche-/Notizrolle ergänzt. Quellen: offizielle Admin-Hilfe und unveränderlicher
Backend-Quellstand; unabhängiges Review der Rechtevorlagen. Befund zu bereits geerbtem
Nutzer-Lesezugriff korrigiert. Keine Konten-/Rollenänderung und keine KIX-Verbindung.
Die Vorlagen bleiben lokal zu verifizieren, keine universelle Minimalrechtezusage.

Direkte Einstiege aus README, Wegweiser, Installation, Paketdialog und klassischer Writer-
Anleitung. 122 lokale Dokumentationsziele geprüft, kein fehlendes Ziel; keine der zuvor
bereinigten privaten Kennungen wieder eingeführt. Lokale Standardsuite: locked Sync,
Ruff check/format, 1.356 Tests / 100% Coverage und Core-Build erfolgreich. Zwei bekannte
Authlib-Abkündigungswarnungen. Reine Dokumentationsänderung, kein neuer Release-Tag.

Leitfadencommit `7d38a826d1cc9af74985deb6d7156bead408b986` mit
CI 46379619240 (historischer privater Vorgänger, Lauf 46379619240)
und Rechtekorrektur `0ec841816e0aab8f52b271683dfc8e9c36df64f6` mit
CI 46379874325 (historischer privater Vorgänger, Lauf 46379874325)
auf main gepusht; beide Ubuntu/macOS erfolgreich einschließlich Paket-/STDIO-Prüfungen.
Die endgültige Vorlage berücksichtigt die konkrete Rechtekombination des gepinnten Backends;
keine automatische Übertragung auf andere Versionen und kein Live-Erfolgsnachweis.

## Unabhängiger Veröffentlichungsumzug (30.11.2026)

Neues Repository unabhängig vom privaten Vorgänger erstellt (kein Fork). Nur main und
31 bereinigte Tags aus frischem Netzwerkklon übertragen; 1.246 erreichbare Objekte ohne
Treffer für die festgelegten privaten Muster. Alle 61 ursprünglichen Commitobjekte lokal
abwesend, drei API-Stichproben: „No commit found“, HTTP 422. Release-MCPB unverändert
mit SHA-256 `58d99ff9e63955fa6f68221b83f1c3147a6aefb64cdb8fe23934b19379fbbe27`.
Keine KIX-Verbindung, Rechteänderung oder Geschäfts-Schreiboperation beim Umzug.

Neue [main-CI 46439523551](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/46439523551)
auf Commit `976d2e18405d02c8c4e4deace645b87d6a56b16c` und
[Tag-CI 46439523759](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/46439523759)
auf `1ac256c7701652fff10ca32d3e861a379899bc48` erfolgreich auf Ubuntu/macOS.
Lokaler locked Sync, Ruff check/format, 1.356 Tests (100% Coverage) und Build erfolgreich;
zwei bekannte Authlib-Abkündigungswarnungen. Repository-ID des neuen Remotes ist unabhängig
vom privaten Vorgänger. Öffentliche Sichtbarkeit und private Sicherheitsmeldungen per API bestätigt.

Anonyme öffentliche Gegenprüfung: Projektseite, README, Lizenz, Release und Sicherheitsseite
HTTP 200; privater Meldeweg verlinkt, keine Testmeldung versendet. Heruntergeladenes MCPB
mit identischem SHA-256. Frischer öffentlicher Klon: 1.253 erreichbare Objekte ohne
Musterbefund, 61 alte Commitobjekte abwesend. Drei alte Commit-Webadressen und privates
Archiv ohne Anmeldung HTTP 404.

Veröffentlichungsdokumentation auf Commit `942b01ba5752ae22d24f5f196ffe5f0666a5031f`:
[CI 46440112458](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/46440112458)
auf Ubuntu/macOS erfolgreich. Dieser Folgeeintrag hält die anschließend bestätigten
anonymen Abrufe fest; Release-Tag und Paketdateien bleiben unverändert.

## Roadmap: macOS und Linux (03.12.2026)

Zugänglichkeit unter macOS und Linux als Produktziel in ROADMAP.md und Produktgrenze
festgehalten. Linux-Einstieg vor CMDB A+B; plattformübergreifende Abnahme für A–G.
C–G bleiben Vorschläge, Linux-Workbench bleibt separat. Keine Runtime-/API-Änderung,
keine native Linux-Erstinstallation oder GUI-Unterstützung mit diesem Dokuschritt behauptet.

Lokale Pflichtprüfungen auf macOS: locked Sync, Ruff check/format, 1.356 Tests mit
100% Statement-/Branch-Coverage und Core-Build erfolgreich. Zwei bekannte
Authlib-Abkündigungswarnungen. Kein Live-KIX-Zugriff. Dokucommit `74a443c`, mit paralleler Roadmap-Ergänzung
ohne Historienumschreibung zusammengeführt und als `ea595ce` auf main veröffentlicht.
[CI des Integrationsstands](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47135240972)
auf Ubuntu und macOS erfolgreich. Kein Versions-Tag für diese reine Dokuänderung.


## CMDB A+B und native Einrichtung 0.31 (03.12.2026)

Drei feste Katalogwerkzeuge und getrennte Schemafreigabe ergänzen Asset-Recherche.
Zwei nicht persistierende Prüfwerkzeuge sammeln wertfreie Befunde; Prepare verwendet
dieselbe reine Prüflogik. Alte Plan-/Digest-/Approval-/Pending-Verträge bleiben erhalten.
Default44 Tools, gemeinsames Paket41, Legacy-Writer13. Native Linux-/macOS-Anleitung und
isolierte installierte Core-Runtime-Prüfung in CI ergänzt. Keine Umsetzung von C–G.

Nach unabhängigem Review breiten KixError-Catch korrigiert: nur Disabled wird Policybericht,
fehlende Workbench-Credentials und geänderte Identität bleiben Toolfehler. Drei Regressionen
zuerst fehlschlagend reproduziert, anschließend erfolgreich; Reviewkorrektur bestätigt.

Lokal macOS: locked Sync, Ruff check/format,1.405 Tests mit100% Statement-/Branch-Coverage,
Core-/Adapterbuild und Distributionsgrenzen erfolgreich. Isoliert installiertes Core-Wheel
ohne Dev-/Adapterpaket: echte STDIO-Discovery, Katalog-/Schema-/Prüfaufrufe und unabhängiges
show/approve synthetisch erfolgreich. MCPB: offizielles gepinntes Schema, extrahierte
locked Runtime, echte STDIO-Discovery und review-only Helfer erfolgreich.
Zwei bekannte Authlib-Abkündigungswarnungen. Keine Live-KIX-, GUI- oder native Linux-
Betreiberabnahme; lokaler Linux-Docker-Daemon fehlt. Ubuntu-CI separat nachzutragen.
Feature-/Tagcommit `4d8ee0e3bc00d04b79f8d58c61948759ec49aa55`, per Fast-forward auf main.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47149339180) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47150204702) erfolgreich
auf Ubuntu und macOS, einschließlich neuem installiertem Core-/STDIO-/CLI-Schritt.
Damit ist der automatisierte Linux-Nachweis bestätigt; native Betreiber-/GUI-/Live-KIX-
Abnahme bleibt offen. [Release v0.31.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.31.0)
mit macOS-Tag-Artefakt und SHA-256 veröffentlicht, kein Tag umgeschrieben.
MCPB-SHA-256: `3a85f9d7b0c55ac459b173e972eaa967c4a6aa51f303647306683a7493c738f1`.
Downloadartefakt vor Veröffentlichung gegen Prüfsummendatei geprüft; identisch zum lokalen
geprüften Build. Reiner Doku-Nachtrag kann Main-Buildmetadaten ändern; Releasebezug ist der Tag.


## Lesende Asset-Identifikation0.32 (03.12.2026)

Paket C: neue begrenzte Identifikationshilfe im Assetmodul, Searchable-Metadaten,
getrennte Identity-/Leserwertprofile auch im Paketdialog und Dateikontext. Normale Suche,
Raw-Definition-Fingerprints, historische Pläne/Freigaben/Pending unverändert.
Default45 Core-Tools, gemeinsames Paket42, Legacy-Writer13. Kein D–G und keine Live-Zugriffe.

Lokal macOS: locked Sync, Ruff check/format,1.454 synthetische Tests mit100% Statement-/
Branch-Coverage, Core-/Adapterbuild und Distributionsgrenzen erfolgreich. Extrahiertes
MCPB mit gepinntem offiziellem Schema, locked Runtime, echtem STDIO und Offline-Helfer
geprüft. Isoliert installiertes Core-Wheel ohne Dev-/Adapterpaket: echte STDIO-Identifikation
mit synthetischen Kandidaten und separate CLI-Freigabe erfolgreich. Zwei bekannte Authlib-
Abkündigungswarnungen. Kein nativer Betreiber-/GUI-/Live-KIX-Pilot.

Unabhängiges statisches Review ohne Produktionsfehler; zusätzlich Versionsschema-Drift,
Rechtefehler beim zweiten Metadatenabruf, einfache/wiederholte Dummy-Gruppen und Widerruf
beider lokalen Profile getestet. Getrennte Treffer, Mehrdeutigkeit, Ergebnis-/HTTP-Bounds,
Timeout, ID-/Klassenbindung und fehlende Werte ohne private Zusatzdaten abgesichert.
Feature-/Tagcommit `60d90083ae84d2097281b9f0b67217d680a624fb`, Fast-forward auf main.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47166513295) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47167055954) erfolgreich
auf Ubuntu und macOS einschließlich installiertem Core-/STDIO-Identifikationsaufruf.
[Release v0.32.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.32.0)
mit geprüftem macOS-Tag-Artefakt und Prüfsumme veröffentlicht; kein Tag umgeschrieben.
MCPB-SHA-256: `973ffe48d02ef792a9e42f469c9d1787cef63309d039f1c502f857013726453c`.
Artefakt gegen Prüfsummendatei geprüft und identisch zum lokalen geprüften Build.
Die automatisierte Linux-Prüfung ist bestätigt, keine native Betreiber-/GUI-/Live-Abnahme.


## Gezielte Nummernidentifikation0.34 (06.12.2026)

`kix_identify_asset_by_number` ergänzt einen verpflichtenden strikten Nummernstring mit
einfacher MCP-Schemaform. Der bestehende kombinierte Aufruf bleibt unverändert kompatibel.
Delegation an dessen Modell/Policy/API-Prüfung: keine neuen Routen, Freigaben, Konvertierungen
oder Schreibabläufe. Core47 Werkzeuge, gemeinsames Paket44, Legacy-Writer unverändert13.

Tests prüfen Nummern mit führenden Nullen, reine Ziffernstrings und alphanumerische Strings
gegen den bisherigen Aufruf sowie JSON-Typ im HTTP-Suchparameter, Pflichtfeld-Schema,
Modul-Auswahl/unerreichbaren Call, ungültige Werte vor Auth, Klassen-Gate und API-Fehler.
Die Erweiterung war vor Implementierung in den Erfolgs-/Discoverytests nicht vorhanden;
der anschließende Gesamtlauf deckte vier veraltete Discovery-Erwartungen auf, die korrigiert
wurden. Final lokal macOS1.539 Tests/100% Statement-/Branch-Coverage, locked Sync, Ruff,
Format, beide Builds, Distributionsgrenze und extrahiertes MCPB mit echter STDIO-Prüfung
erfolgreich. Zwei bekannte Authlib-Warnungen. Unabhängiges Review ohne Produktionsbefund;
ein Doku-Befund zur historischen CI-Zuordnung korrigiert.

Separat installierter Core ohne Dev-/Adapterpaket: Runtimegrenze, echte STDIO-Discovery,
neuer Nummernaufruf mit führender Null, Integer-Abweisung und bisherige synthetische
CLI-Freigaben erfolgreich. Keine Live-KIX- oder GUI-Abnahme des neuen Produktwerkzeugs
behauptet. Veröffentlicht als [v0.34.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.34.0),
Commit `7eabcb7a5165fa94bb9f710679f9be724cf79ca7`.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47688369417) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47688372300) jeweils
Ubuntu/macOS erfolgreich, einschließlich installiertem Core, neuem STDIO-Nummernaufruf
und MCPB-Prüfung. Releasepaket aus macOS-Tag-CI; Manifestversion/Prüfsumme abgeglichen:
`c089451dea97ff5b69f624a08009cafb5e5db57a5162aeb39b70d92e30239702`.

## Leser-Konfiguration und Fehlerdiagnose0.33.1 (06.12.2026)

Das gemeinsame Paket normalisiert ausschließlich leere/Whitespace-Eingaben der vier optionalen
JSON-Leserfelder auf deaktivierte Standardwerte. Nicht leeres ungültiges JSON und falsche
Strukturen bleiben Fehler. Credentials und Writerregeln werden nicht ergänzt. Asset-Schema,
Attribute, Kataloge und Identifikation verwenden eine gemeinsame redigierte Lesefehlermeldung
statt des bisherigen Writer-/Approval-Hinweises; kontrollierte API-Fehler bleiben erhalten.

Regression zuerst reproduziert: vier neue Tests schlugen vor der Korrektur fehl. Danach
lokal macOS1.527 synthetische Tests,100% Statement-/Branch-Coverage, locked Sync, Ruff,
Format, Core-/Adapterbuild, Distributionsgrenzen und extrahiertes MCPB mit echter STDIO-
Discovery/Tool-Aufruf erfolgreich. Separat installierter Core ohne Dev-/Adapterpaket:
Diagnose, synthetische native STDIO-Aufrufe und unabhängige CLI-Freigabe erfolgreich.
Zwei bekannte Authlib-Abkündigungswarnungen. Unabhängiges Review ohne offenen Befund.

Zusätzlicher Grenztest weist Integer-Assetnummern vor Auth ab. Der vorhandene positive
Stringtest erhält führende Nullen. Das ist kein Nachweis der Argumentübertragung in jedem
Desktop-Client. Keine Live-KIX-Zugriffe für diese Korrektur; keine zusätzlichen Schreibrechte
oder Änderungen an Plan-/Digest-/Pending-Verträgen. Öffentliche Beispiele bleiben synthetisch.
Veröffentlicht als [v0.33.1](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.33.1),
Commit `439bd4c3e1aa120ad343e7df0b2f02d806641458`.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47685095370) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47685097371) jeweils
Ubuntu/macOS erfolgreich, einschließlich installierter Core-Runtime und MCPB-Prüfung.
Releasepaket aus dem macOS-Tag-CI-Artefakt, Manifestversion und SHA-256 abgeglichen:
`63e2cfffbbb4cf53272062d4fe8f23798d0c9327f5e2ef9b699c1a62a9cdbbd7`.

## Einzelne GeneralCatalog-Auswahlfelder0.33 (D1,03.12.2026)

Schema/Reader/Validate/Prepare/Approve/Execute ergänzen einzelne GeneralCatalog-Blätter
mit expliziten Klassen-/Feld-/Katalog-/ID-Freigaben. Neue Pläne binden Katalogdaten in
optionalem choice_guard; alte Textpläne/Workbenchprofile lassen neue leere Felder aus.
Keine Historien-/Digestmigration und keine neuen Geschäfts-Schreibpfade. Default46 Tools,
gemeinsames Paket43, Legacy-Writer13. Kein D2/D3, keine produktiven Zugriffe.

Lokal macOS: locked Sync, Ruff check/format,1.522 synthetische Tests mit100% Statement-/
Branch-Coverage, Core-/Adapterbuild, Distributionsgrenzen und extrahiertes MCPB mit
gepinntem Schema/locked Runtime/echtem STDIO erfolgreich. Installiertes Core-Wheel ohne
Dev-/Adapterpaket prüft Auswahlabfrage, Vorbereitung, unabhängiges CLI-show/approve und
bisherigen Textplan. Ein fehlender Mock im neuen Runtime-Test wurde durch Netzwerksperre
aufgedeckt und korrigiert; anschließend erfolgreich. Zwei bekannte Authlib-Warnungen.

Unabhängiges Review und Nachprüfung ohne offenen Befund. Cache-Klassenbindung sowie
Backendgültigkeit leer/"0"-Namen/-Katalogklassen explizit abgesichert. Tests prüfen ungültige
Retain-Werte, explizite Ersetzung, Policy-/Schema-/Katalogdrift vor/nach POST, Pending-/Replay,
Budget, IDs, Rechte, Datenschutz und historische Verträge. Kein Betreiber-/GUI-/Live-KIX-
Nachweis.
Feature-/Tagcommit `dc8ae546246ba17175968e38c45036c24e6451c8`, Fast-forward main.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183120973) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183930165) Ubuntu/macOS
erfolgreich, einschließlich installiertem Core mit STDIO-Auswahlablauf und CLI-Freigabe.
[Release v0.33.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.33.0) mit
verifiziertem macOS-Tag-Artefakt und Prüfsumme veröffentlicht; kein Tag umgeschrieben.
MCPB-SHA-256: `31534102d3f1142218723c1baf48de565b8c96873e4bc7b9e79f89bb5e09da7d`.
Artefakt gegen Prüfsummendatei geprüft und identisch zum lokalen geprüften Build.
Automatisierter Linux-Nachweis bestätigt; Betreiber-/GUI-/Live-Abnahme weiterhin offen.

## Gemeinsames CMDB-Profil 0.35

Versionsgebundenes, passwortfreies CMDB-Profil für das Desktop-Paket und den nativen
STDIO-Einstieg. Lokales Lesen und Schreiben verwenden unabhängige Projektionen. Bestehende
Eingabewege bleiben verfügbar. Zusätzliche Prüfungen decken Zielwechsel, Richtlinienwechsel,
separate lokale Freigabe und den Schutz früherer Planformate ab.

Der installierte Core und das extrahierte MCPB werden mit synthetischen Daten geprüft.
Die praktische Erstinstallation mit realem Linux-Client und ein Live-KIX-Lauf sind separat.

Lokal bestanden locked Sync, Ruff, Format und 1.567 synthetische Tests mit 100 Prozent
Statement- und Branch-Coverage (zwei bekannte Authlib-Warnungen). Core- und Adapter-Build,
installierte Core-Runtime ohne Dev-Abhängigkeiten sowie das extrahierte MCPB bestanden die
synthetischen STDIO- und lokalen CLI-Prüfungen.

Feature-/Tagcommit `0a1a2e64f60717d59d391dc16263e5be2c6df692`.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/48598333845) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/48598331744)
auf Ubuntu und macOS erfolgreich.
[Release v0.35.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.35.0)
enthält das macOS-Tag-CI-Artefakt und die verifizierte SHA-256-Prüfsumme
`97d416fce0e402115e7d4aac23f51718a76c484fa958e3949b62d14f16fe8b9e`.


## Nativer Einrichtungscheck 0.36

Ein Befehl für optionale lokale CMDB-Profilprüfung und echten STDIO-Start im Diagnosemodus.
Der Live-Schritt bleibt explizit und verwendet den vorhandenen begrenzten Reader-Aufruf.
Der Kurzbericht trennt Start, Zugriff und Sitzungsbereinigung. Ein HTML-403 wird als
möglicher HTTP-Gateway-Block gekennzeichnet, ohne den Antworttext zu lesen oder auszugeben.

Lokal: locked Sync, Ruff, Format, 1.586 synthetische Tests und 100 Prozent Statement-
und Branch-Coverage; zwei bekannte Authlib-Warnungen. Core-/Adapter-Build und isoliert
installierter Core mit Setup-Check über echtes STDIO, extrahiertes MCPB und synthetische
CLI-Freigabe geprüft. Betreiberabnahme mit realem Linux-Client und Live-KIX bleibt separat.

Feature-/Tagcommit `c29543446554a0b6044ab85f2a5ad4a73cea737c`.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/48643631935) und
[Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/48643631250)
auf Ubuntu und macOS erfolgreich.
[Release v0.36.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.36.0)
enthält das macOS-Tag-CI-Artefakt und die verifizierte SHA-256-Prüfsumme
`a009614b0b10b867bcd0600542372e39dbba8252240057c2309f43bbd2cb8d02`.


## Live-Test auf dem Betreiber-Testsystem (17.12.2026)

Ziel war ein vom Betreiber ausdrücklich als Testsystem freigegebenes KIX; Live-Lese- und
Schreibtests waren dort für diesen Lauf operationsbezogen freigegeben. Hostname und
Objektkennungen sind hier wie in den übrigen Einträgen nicht aufgeführt.

### Desktop-Paket 0.34.0 (Claude Desktop, gemeinsamer Modus)

Recherchekontext im Modus combined, Writer-Kontext mit Dialog-Snapshot-Profil; aktiv waren
ausschließlich die Operationen add_note und update_asset.

- `kix_check_connection`: Status ok, authentifiziert; Tickets, Assets, Kontakte,
  Organisationen und FAQ-Kategorien jeweils endpoint_ok mit HTTP 200 und Sample.
- add_note: `kix_prepare_ticket_note` auf ein Testticket, lokale Freigabe durch den
  Betreiber im Helfer „KIX Freigabe.command“, danach `kix_add_ticket_note` mit neuer
  Artikel-ID und replayed false. Payload intern, DoNotSendEmail=1, NoAgentNotify=1.
- update_asset: `kix_validate_asset_update` ready_for_prepare true ohne Befunde. Ein erster
  Plan lief vor der Freigabe über die TTL ab und wurde neu vorbereitet; nach lokaler Freigabe
  im Helfer setzte `kix_update_asset` an einem Testasset das Feld `SectionGeneral.Model` von
  „Pilot v2“ auf „Pilot v3 (Live-Test 17.12.2026)“ mit neuer Versions-ID, replayed false.
  Rücklesen per `kix_get_asset_attributes`: neuer Wert gesetzt, Vendor, SerialNumber und
  OperatingSystem unverändert.
- Nicht live geprüft (im Writer-Profil deaktiviert): Ticketanlage, Statuswechsel, Assetanlage.
- Bedienbefund: Die Eingabe „1“ im Dialogmodus beendet den Helfer mit Fehler (erwartet,
  weil die Einrichtung nur im Erweiterungsdialog erfolgt); der Helfer musste neu gestartet
  werden. Eine klarere Meldung statt des Abbruchs ist noch offen.

### E1 `kix_list_asset_relations` (main e79d9aa, Version 0.36.0)

Echter STDIO-Prozess in einer Linux-VM mit
`KIX_MCP_MODULES=["connection","assets","asset_links"]`.

- Modul-Gating: mit Modul gelistet (14 Tools); ohne Modul (`["assets"]`) nicht gelistet
  (12 Tools), ein Aufruf ergibt „Unknown tool“.
- Validierung live ohne Netzwerk: limit=0, limit=21, offset=-1 und asset_id=0 abgewiesen.
- Blocker A: Der Session-Client nutzt `trust_env=False`; die VM erreicht das Netz nur über
  einen HTTP-Proxy, daher connection_failed. Nur für den Test wurde per Wrapper außerhalb des
  Repositorys `trust_env=True` gesetzt, Produktcode unverändert. Auf dem Mac ohne Proxy nicht
  betroffen. Offene Betreiberentscheidung, ob es eine ausdrückliche, standardmäßig
  abgeschaltete Proxy-Option geben soll. Gegenargument: Der Proxy sieht den gesamten
  KIX-Verkehr einschließlich Anmeldung.
- Blocker B: Anmeldung mit der lokalen Legacy-Leserkonfiguration ergab HTTP 401 (vermutlich
  veraltete Zugangsdaten); der Desktop-Kontext authentifizierte am selben Tag erfolgreich.
- **Offen, nicht live geprüft:** echte Asset–Asset-Linkauflösung (direction, link_type,
  Status der Gegenstelle), ob auf dem Testsystem solche Links existieren, serverseitige Wirkung
  des SourceObject/TargetObject-Filters, offset > 0, der 404-Pfad und eine mögliche
  `link_object`-Nebenwirkung der Linksuche.



## Freigabehelfer und Asset-Beziehungen E1 0.37

Enthält den vereinfachten lokalen Freigabehelfer (Enter = Vorschlag prüfen/freigeben, offene
Vorschläge des aktiven Profils werden offline selbst gefunden, Tippfehler beenden nicht) und
das opt-in-Modul `asset_links` mit `kix_list_asset_relations`. Das Modul ist weder im Default
noch im Desktop-Paket: Core47 Werkzeuge, gemeinsames Paket44, Legacy-Writer13.
Live-Stand siehe Abschnitt zum Betreiber-Testsystem vom 17.12.2026; E1-Linkauflösung und die
praktische Helferabnahme in Claude Desktop sind weiterhin offen.

Lokal: locked Sync, Ruff, Format, 1.652 synthetische Tests und 100 Prozent Statement-
und Branch-Coverage; zwei bekannte Authlib-Warnungen. Core-/Adapter-Build,
Distributionsgrenze, isoliert installierter Core mit echtem STDIO und synthetischer
CLI-Freigabe sowie gebautes und geprüftes MCPB erfolgreich. Keine Live-KIX-Prüfung.

## Linux-Betreiberabnahme L2 (19.12.2026)

Stufe L2 aus dem [Plan](../superpowers/plans/2026-12-17-linux-abnahme.md): eigene Wegwerf-VM
(Ubuntu 24.04 LTS Cloud-Image, x86_64, 2 vCPU, 4 GB RAM), Release-Tag **v0.37.0**
(`9e832343d4084e828dc4740c4aed02839adf4b0a`), Betreiber-Testsystem wie am 17.12.2026.
Hostname, Konten und Objektkennungen werden wie in den übrigen Einträgen nicht aufgeführt.

- **Installation ohne Dev-Paket:** uv 0.14.0 per offiziellem Installer, Python 3.13 von uv,
  `git clone --depth 1 --branch v0.37.0`, `uv sync --locked --no-dev` ohne Befund.
- **Lesekonfiguration:** private `.env` (Ordner 700, Datei 600), Passwort verdeckt per
  `read -s` erfasst. `kix-cmdb check-setup --live` aus dem Konfigurationsordner:
  - zunächst `possible_http_gateway_denial` – korrekt erkannt: Der vorgeschaltete Reverse-Proxy
    beschränkte den API-Namen per IP-Zugriffsliste an der Location auf eine andere Quelladresse
    (Proxy-Protokoll `access forbidden by rule`). Nach befristeter Zulassung der Test-VM:
  - `read_blocked` / Anmeldung abgelehnt – Tippfehler beim langen Passwort an der seriellen
    Konsole (kein Einfügen möglich). Nach erneuter Eingabe per SSH (Einfügen) **authenticated true**.
- **STDIO-Discovery** mit realem Prozess (`fastmcp`-Client, `StdioTransport`, Arbeitsordner =
  Konfigurationsordner, `KIX_MCP_MODULES` ungesetzt): **47 Werkzeuge**, `server_info`
  0.37.0 ready/stdio, `kix_check_connection` ok und authentifiziert (fünf Endpunkte HTTP 200).
- **Lesewerkzeuge live:** `kix_list_tickets` (5), `kix_list_assets` (2),
  `kix_list_ticket_asset_links` für fünf Tickets ohne Fehler, jeweils 0 Verknüpfungen. Gegenprobe
  über Desktop 0.36.0 (`kix_list_asset_ticket_links`): Das Testsystem enthält derzeit keine
  Ticket–Asset-Verknüpfung; der Positivfall bleibt offen. Das opt-in-Modul `asset_links`
  (`kix_list_asset_relations`, E1) war nicht aktiviert und wurde hier **nicht** geprüft.
- **Schreiben mit unabhängiger CLI-Freigabe:** vorhandene private `.env.write` des Betreibers
  per `scp` übertragen (nur Ticketanlage konfiguriert). `KIX_WRITE_ENABLED` stand auf `false`
  und wurde nur für den Test auf der VM eingeschaltet. `kix_prepare_ticket` → Vorschau
  geprüft (Testsystem, eigenes Schreibkonto, interne Notiz, `CustomerVisible` 0,
  `DoNotSendEmail` 1, `NoAgentNotify` 1) → Betreiber: `kix-write approve --plan-id … --sha256 …`
  (`approved: true`) → `kix_create_ticket`: neue Ticket-ID, `replayed false`. Rücklesen über
  `kix_get_ticket`: Titel, Queue, Status, Priorität und Typ wie geplant.
- **MCPB unter Linux:** `scripts/build_desktop_bundle.py` und `scripts/check_desktop_bundle.py`
  laufen auch unter Linux x86_64 erfolgreich (Schema, Allowlist, gesperrte Laufzeit, echtes
  STDIO, synthetischer Writer-Helfer). Linux-Build: 194.108 Byte, SHA-256
  `4e4f2bfe109db780353f1f8add11d1ee1a55a62cc006976ec689048c5eedb3b1`.

Doku-Befunde aus der Abnahme sind in [Native Einrichtung](../native-installation.md)
eingearbeitet: Variablenname `KIX_BASE_URL`, dotenv relativ zum Arbeitsverzeichnis,
verdeckte Passworteingabe und SSH statt Konsole, Gateway-Block durch Proxy-Zugriffslisten,
Schreib-Hauptschalter und Pflichtwerte der Ticketanlage, `kix-write approve` ohne
zusätzliche **ja**-Abfrage.

Offen: L3 (realer MCP-Client unter Linux), E1 `asset_links` live, Positivfall für
Ticket–Asset-Verknüpfungen, Notiz- und Asset-Schreiben unter Linux.

## F1 Verknüpfungen schreiben live (19.12.2026, 0.38)

Testsystem wie oben, Linux-Client über STDIO (`KIX_MCP_MODULES` mit `ticket_asset_links` und
`link_writes`), eigenes Schreibkonto mit zusätzlicher Rolle nur für `/links` (READ, CREATE,
DELETE). Ohne READ auf `/links` scheiterte die Vorschau erwartungsgemäß mit Rechtefehler.

- `kix_prepare_link` Ticket→ConfigItem, Typ `Normal`: Vorschau mit Nummern und Namen beider
  Objekte; lokale Freigabe mit `kix-link-write approve`; `kix_create_link`: neue `LinkID`,
  `replayed false`. Rücklesen mit `kix_list_ticket_asset_links`: eine aufgelöste Verknüpfung
  (damit auch erster Positivfall dieses Lesewerkzeugs).
- Erneute Vorschau derselben Verknüpfung: abgelehnt („already exists“), kein Schreiben.
- `kix_prepare_link_removal` bindet LinkID, Quelle, Ziel und Typ; nach Freigabe
  `kix_remove_link` erfolgreich, Rücklesen leer. Testsystem danach im Ausgangszustand.
- Live bestätigt: `POST /links` liefert `LinkID`; `DELETE /links/{LinkID}` erfolgreich.
  Nur synthetisch: Asset–Asset, veraltete LinkID, unklarer Ausgang.


## D2b Kontaktreferenzen schreiben live (19.12.2026)

Testsystem wie oben, Linux-Client über STDIO, Schreibkonto mit zusätzlichem READ auf
`/contacts`. Ziel: Standardfeld „Assigned Contact“ (`SectionOwner.OwnerContact`) der Klasse
Computer, CountMax 25, im Testasset bisher leer.

- Erster Versuch ohne Katalogprofil: Vorschau blockiert („not approved in the bound catalog
  policy“), weil das Update den erhaltenen Katalogwert „Type“ mitsendet und D1 auch erhaltene
  Werte prüft. Nach Eintrag genau dieses Werts in `KIX_WRITE_ASSET_CHOICE_FIELDS` lief die
  Vorschau. Betreiberhinweis: Für Updates braucht jedes gesetzte Katalogfeld des Assets ein
  Writer-Profil, auch wenn es nicht geändert wird.
- `kix_prepare_asset_update` mit `{"contact_ids": [2, 3]}`: `contact_changes` vorher
  `missing`, nachher beide Kontakte mit ValidID 1; lokale Freigabe mit `kix-asset-write
  approve`; `kix_update_asset`: neue Version, `replayed false`, Rückprüfung bestanden.
- Live bestätigt: mehrwertiges Contact-Feld als Liste schreiben, Kontaktprüfung per
  `GET /contacts/{id}` im Writer-Konto. Nur synthetisch: ungültige, nicht lesbare oder nicht
  freigegebene Kontakte, Drift zwischen Vorschau und POST, 40-Referenzen-Grenze.

## Ticketfelder ändern live: Prioritätswechsel (24.12.2026, unveröffentlicht)

Testsystem wie oben, Claude Desktop unter macOS mit Testpaket 0.40.2 aus dem Pull Request
(52 Werkzeuge), Schreibrichtlinie aus einem Betreiberprofil mit `set_fields` und einer
Ziel-Liste für Prioritäten.

- `kix_prepare_ticket_fields` an einem offenen Testticket, Freigabe im Helfer **KIX
  Freigabe**, `kix_set_ticket_fields`: Priorität geändert, Quittung
  `changed_and_bound_fields`, Sperre unverändert.
- Befund zur Einrichtung: Mit Betreiberprofil dürfen die Richtlinienfelder des Dialogs nicht
  gefüllt sein; sonst sind alle Schreibfunktionen gesperrt. Die Meldung dazu war bis 0.40.2
  für jede Ursache gleich und nennt ab dem Folgestand die betroffenen Felder.
- Nicht geprüft: Queue, Typ, Besitzer, Verantwortlicher, mehrere Felder in einem Plan,
  Benachrichtigungen. Objektkennungen werden wie in den übrigen Einträgen nicht aufgeführt.


## Abgelehnte Asset-Anlage im Helfer abgeschlossen (30.12.2026, unveröffentlicht)

Testsystem wie oben, macOS mit einem lokalen Testpaket 0.40.5 aus diesem Stand und dem Stand der
Asset-Verweise. Ausgangslage: eine wegen fehlender Klassenrechte abgelehnte Anlage in der Klasse
Building, lokal `pending` ohne Asset-ID, Klasse gesperrt.

- Vor dem Abschluss mit Leserecht auf alle Klassen geprüft: Klasse Building leer.
- Aktion 3 im Helfer fand den Vorgang ohne Eingabe einer Plan-ID, obwohl seine Frist abgelaufen
  war. Nach Befund und `ja`: Plan `closed_not_written`, Sperrdatei umbenannt und erhalten.
- Danach in derselben Klasse neu vorbereitet, im Helfer freigegeben, angelegt und zurückgelesen;
  `replayed false`. Es entstand genau ein Asset dieses Namens.
- Nicht live geprüft: mehrere ungeklärte Vorgänge, Notiz und Asset gemischt, Abschluss nach
  Profiländerung, unterbrochener Abschluss (nur synthetisch).

## Bestandsübernahme Teil 1 und Sammelfreigabe live (25.12.2026, unveröffentlicht)

Testsystem wie oben, Claude Desktop unter macOS mit Testpaket 0.40.3 vom Stand auf main,
Schreibrichtlinie aus einem Betreiberprofil mit `create_asset`, zehn Feldern der Klasse Computer
und dem Verknüpfungstyp `DependsOn`.

- 19 Assets (5 physische Geräte, 14 VMs und Container) mit `kix_prepare_asset` vorbereitet, im
  Helfer mit **alle** und einem **ja** freigegeben, mit `kix_create_asset` einzeln ausgeführt:
  19 von 19 bestätigt, `replayed false`.
- 14 Verknüpfungen Asset–Asset (VM hängt vom Host ab) auf demselben Weg: 14 von 14 bestätigt.
- Rücklesen mit `kix_list_assets` und `kix_list_asset_relations`: alle Assets vorhanden, jede VM
  am richtigen Host, alle Gegenstücke aufgelöst. Damit ist auch das Lesen von Asset-Beziehungen
  live mit mehreren Verknüpfungen belegt.
- Die Frist von 15 Minuten je Plan reichte für beide Gruppen.
- Befunde für Anwender: Die Klasse Computer verlangt ein Datum der Erstnutzung; für VMs ohne
  bekanntes Datum braucht es eine Betreiberentscheidung samt Hinweis im Asset. IP-Adressen liegen
  in einer wiederholten Gruppe, die der Server nicht schreibt; sie stehen vorerst in der
  Beschreibung. Bei einem Betreiberprofil muss zusätzlich der Funktionsschalter im
  Erweiterungsdialog an sein.
- Nicht geprüft: Dienste als eigene Assets, Sammelfreigabe mit Tickets, gemischte Gruppen,
  geänderte oder abgelaufene Vorschläge in einer Live-Gruppe.

## Bestandsübernahme Teil 2: Netz, Computer und Hardware live (30.12.2026, unveröffentlicht)

Testsystem wie oben, macOS mit einem lokalen Testpaket, das PR #31 und PR #32 zusammen enthielt.
Aufruf der installierten Paketwerkzeuge über eine lokale Befehlszeile; jede Freigabe als
Sammelfreigabe im lokalen Helfer. Namen und Adressen bleiben außerhalb des Repos.

| Schritt | Pläne | Ergebnis |
|---|---|---|
| Netz mit Adresse, Subnetzmaske und Gateway anlegen | 1 | bestätigt |
| Vorhandene Computer um Netzwerkanschluss und Netzverweis ergänzen | 19 | bestätigt |
| Computer mit Netzwerkanschluss anlegen | 8 | bestätigt |
| VM mit ihrem Host verknüpfen (`DependsOn`) | 2 | bestätigt |
| Hardware anlegen, 17 von 18 mit Netzwerkanschluss | 18 | bestätigt |

- Alle 48 Pläne ohne Wiederholung ausgeführt, keine ausstehende Sperre. KIX erzeugte je Netzverweis
  selbst eine Verknüpfung `ConnectedTo`; am Netz danach 44 Verknüpfungen, seitenweise zurückgelesen.
- Klasse Hardware erstmals beschrieben. Das Schreibprofil wurde dafür lokal um die Klasse ergänzt;
  offene Pläne gab es dabei nicht.
- Offen gelassen: das optionale Auswahlfeld „Type“ der Klasse Hardware, weil der Katalog im
  Leserprofil nicht freigegeben ist.
- Einschränkung der Daten: Anschlussname, DHCP und Erstnutzung sind teils angenommen und in KIX so
  vermerkt. Drei Geräte waren zum Zeitpunkt der Übernahme im Netz nicht erreichbar.
- Nicht geprüft: Standorte, Software, Dienste und mehrere Anschlüsse je Gerät.

## Bestandsübernahme Teil 2: Dienste live (31.12.2026)

Testsystem wie oben, Claude Desktop unter macOS mit dem Paket 0.41.0. Aufruf der Werkzeuge direkt
über MCP, Schreibrichtlinie aus einem Betreiberprofil; jede Freigabe als Sammelfreigabe im lokalen
Helfer. Namen und Adressen bleiben außerhalb des Repos.

| Schritt | Pläne | Ergebnis |
|---|---|---|
| Dienste (Klasse Service) mit Typ, Kritikalität, Beschreibung und Verweis auf ihren Server anlegen | 20 | bestätigt |
| Weitere Abhängigkeiten verknüpfen (`DependsOn`) | 5 | bestätigt |

- Feldbefund vorab gelesen: `SectionGeneral.Criticality` ist Pflicht, Typ und Kritikalität sind
  Katalogfelder. `SectionDependencies.RequiredAsset` nimmt genau ein Ziel auf.
- KIX erzeugte zu jedem Verweis in `RequiredAsset` selbst genau eine Verknüpfung `DependsOn` vom
  Dienst zum Server, wie in der Vorschau unter `automatic_link` angegeben. Ziele der Klassen
  Computer und Hardware sind belegt.
- Die fünf übrigen Verknüpfungen betreffen Dienste mit mehreren Servern und einen Dienst, der einen
  anderen Dienst braucht. Danach 25 Verknüpfungen, von allen 20 Diensten aus zurückgelesen.
- Alle 25 Pläne ohne Wiederholung ausgeführt (`replayed false`). Die Frist von 15 Minuten reichte
  für beide Gruppen.
- Befund Bedienung: Nach einer Änderung an der Profildatei lehnt der laufende Server Schreibvorgänge
  ab, bis Claude Desktop neu gestartet ist. Neue Lesefreigaben gelten erst, wenn der Dialog
  gespeichert und Claude Desktop neu gestartet wurde.
- Einschränkung der Daten: Die Kritikalität ist überwiegend eine Einschätzung und keine gemessene
  Größe.
- Nicht geprüft: `RequiredService`, `ParentService`, Service-Owner, SLA-Zuordnung, Änderung eines
  Dienstes und Entfernen von Verknüpfungen mit diesem Paket. Attributwerte wurden bei einem Dienst
  zusätzlich über das Lesewerkzeug geprüft, bei den übrigen durch die Rückprüfung beim Anlegen.

## Bestandsübernahme Teil 2: Standorte und Räume live (31.12.2026)

Testsystem, Paket und Freigabeweg wie bei den Diensten. Namen und Adressen bleiben außerhalb des
Repos.

| Schritt | Pläne | Ergebnis |
|---|---|---|
| Standort (Klasse Location) mit Notiz anlegen | 1 | bestätigt |
| Gebäude (Building) mit Verweis auf den Standort anlegen | 4 | bestätigt |
| Räume (Room) mit Notiz anlegen, 14 davon mit Verweis auf ihr Gebäude, 12 mit Etage | 15 | bestätigt |
| Vorhandene Geräte ihrem Raum oder Gebäude zuordnen (9 Computer, 18 Hardware) | 27 | bestätigt |
| Notiz eines Raums ändern | 1 | bestätigt |

- Feldbefund vorab gelesen: Die Klassen Location, Building und Room haben kein Pflichtfeld. Location
  hat kein Elternfeld; `SectionGeneral.ParentLocation` verweist bei Building auf Location und bei
  Room nur auf Building. Die Etage ist das Textfeld `SectionGeneral.Floor` der Klasse Room.
- `SectionGeneral.Location` nahm bei Hardware sowohl einen Raum als auch direkt ein Gebäude an. Bei
  Computer ist in diesem Lauf nur der Raum belegt.
- KIX erzeugte zu jedem der 45 Verweise selbst genau eine Verknüpfung `Includes` vom übergeordneten
  Ort, wie in der Vorschau unter `automatic_link` angegeben. Alle 45 zurückgelesen.
- Ein Raum ohne Gebäude und Etage ließ sich anlegen und Geräten zuordnen.
- Weil jeder Verweis ein vorhandenes Ziel braucht, waren vier Freigaberunden nötig: Standort,
  Gebäude, Räume, Geräte. Alle 48 Pläne ohne Wiederholung ausgeführt (`replayed false`).
- Befund Bedienung: Die Vorschau von `kix_prepare_asset_update` nennt vom geänderten Asset nur die
  ID, nicht den Namen. Die Zuordnung von ID und Name wurde deshalb vorher über
  `kix_list_assets` geprüft.
- Einschränkung der Daten: Ein Teil der Orte ist aus der Netzverkabelung abgeleitet oder beruht auf
  Angaben des Betreibers und wurde nicht vor Ort geprüft.
- Nicht geprüft: Adressfelder, Raumbezeichnung, Wechsel eines bereits gesetzten Orts und Leeren des
  Verweises. Die Attributwerte wurden durch die Rückprüfung beim Schreiben geprüft, nicht zusätzlich
  über das Lesewerkzeug.

## Bestandsübernahme Teil 2: Software live (31.12.2026)

Testsystem, Paket und Freigabeweg wie bei den Diensten. Programm- und Gerätenamen bleiben
außerhalb des Repos.

| Schritt | Pläne | Ergebnis |
|---|---|---|
| Programme (Klasse Software) mit Produkt, Hersteller, Beschreibung und Notiz anlegen, 14 davon mit Version | 17 | bestätigt |
| Programme bei vorhandenen Computern eintragen, bei zwei davon zugleich das Betriebssystem ändern | 16 | bestätigt |
| Nur das Betriebssystem eines weiteren Computers ändern | 1 | bestätigt |

- Feldbefund vorab gelesen: Die Klasse Software hat kein Pflichtfeld. Die Version ist ein Unterfeld
  des Produkts und wird als Gruppenzeile geschrieben (`SectionGeneral.Product#1` und
  `SectionGeneral.Product#1.Version`). Ohne bekannte Version blieb das Unterfeld leer.
- Die Klasse Software hat kein Verweisfeld auf Computer. Die Zuordnung steht beim Computer in
  `SectionSoftware.InstalledSoftware` (bis 25 Werte, Zielklasse Software). Ein Computer erhielt
  zwei Programme in einem Plan.
- KIX erzeugte zu jedem der 17 Verweise selbst genau eine Verknüpfung `RelevantTo` vom Computer zum
  Programm, wie in der Vorschau unter `automatic_link` angegeben. Alle 17 zurückgelesen.
- Zwei Freigaberunden: erst die Programme, dann die Computer.
- Befund Frist: Beim ersten Anlauf der zweiten Runde waren die 17 Pläne abgelaufen, bevor sie
  ausgeführt wurden. Der Server lehnte den ersten Plan ab. Zu keinem der 17 Pläne lagen Freigabe
  oder Pending-Marker vor, das Ziel des ersten Plans hatte keine neue Verknüpfung. Danach wurden
  dieselben Änderungen neu vorbereitet, neu freigegeben und ausgeführt. Bei großen Runden sind
  15 Minuten für Durchsicht und Ausführung knapp.
- Einschränkung der Daten: Die meisten Versionen stammen aus der Dokumentation des Betreibers, nicht
  von den Systemen selbst. Eine Version in der CMDB veraltet mit jedem Update.
- Nicht geprüft: Typ, Lizenztyp und Lizenzschlüssel (Schlüssel werden bewusst nicht übernommen),
  Wechsel oder Leeren eingetragener Programme und eine Verknüpfung zwischen Dienst und Programm.
  Das Betriebssystem wurde bei allen drei Computern zusätzlich über das Lesewerkzeug geprüft, die
  Felder der Programme nur durch die Rückprüfung beim Schreiben.

## Bestandsübernahme: Abnahme durch den Betreiber (31.12.2026)

Der Betreiber hat die Zuordnung anhand einer Übersicht abgenommen, die ausschließlich lesend aus dem
Testsystem erstellt wurde (`kix_list_assets`, `kix_list_asset_relations`,
`kix_get_asset_attributes`).

- 4 Hosts und 16 VMs: Jede VM ist mit genau einem Host verknüpft.
- 20 Dienste: Jeder ist mit mindestens einem Gerät verknüpft, 13 davon mit einer VM.
- 4 VMs und 3 weitere Rechner tragen keinen Dienst. Bei einer dieser VMs wünscht der Betreiber eine
  Ergänzung am vorhandenen Dienst; sie ist nicht Teil dieses Nachweises.
- Grenze: Geprüft wurde der Stand in KIX. Ein erneuter Abgleich mit der Virtualisierung fand bei der
  Abnahme nicht statt.

## Verweise und Gruppen in Assets live (30.12.2026, unveröffentlicht)

Testsystem wie oben, macOS mit Testpaket 0.40.4 vom Stand dieses Branches, Betreiberprofil mit
Verweisfreigabe für Location/ParentLocation und einer Zeile `NetworkAddress#1`. Aufruf der
installierten Paketwerkzeuge über eine lokale Befehlszeile; jede Freigabe im lokalen Helfer.
Ausschließlich eigens angelegte Test-Assets.

- Zwei Räume und ein Netz angelegt, das Netz mit Adresse, Subnetzmaske und Gateway in einer
  Gruppenzeile: 3 von 3 bestätigt, Rückprüfung der Werte eingeschlossen.
- Computer mit Verweis auf den ersten Raum angelegt: KIX erzeugte selbst genau eine Verknüpfung
  `Includes` vom Raum zum Computer, wie in der Vorschau unter `automatic_link` angegeben.
- Verweis auf den zweiten Raum geändert: neue Verknüpfung zum zweiten Raum, die alte war gelöscht;
  von allen drei Assets aus zurückgelesen.
- Netzwerkanschluss an diesem Computer ergänzt: eine Zeile `NIC#1` mit Name, Auswahlfeld
  `IPoverDHCP`, einer IP-Adresse und Verweis auf das Netz. Bestätigt samt Rückprüfung; KIX erzeugte
  `ConnectedTo` vom Computer zum Netz, die Standortverknüpfung blieb erhalten.
- `kix_get_asset_schema` für die Klasse Service gelingt mit der Korrektur der Längenangabe.
- Befund Rechte: Ein erster Versuch in der Klasse Building wurde beim Anlegen abgelehnt; es entstand
  kein sichtbares Asset. Nach Ergänzung von `Base::Asset` (CREATE, READ, UPDATE) für alle Klassen
  gelangen die Anlagen in Room und Network. Die Vorbereitung hatte das fehlende Recht nicht gezeigt.
- Befund Produkt: Der abgelehnte Versuch bleibt lokal als ungeklärt gesperrt und blockiert weitere
  Anlagen in Building. Der Helfer konnte zu diesem Zeitpunkt nur Notizen abschließen; seit PR #32
  auch abgelehnte Asset-Anlagen (siehe oben).
- Nicht geprüft: mehrwertige Verweise, mehrere Zeilen oder IP-Adressen je Anschluss, das Löschen von Hand angelegter Verknüpfungen gleichen Typs.

## Release 0.41.0 (31.12.2026)

[Release v0.41.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.41.0), Desktop-Paket mit 52 Werkzeugen. Es enthält die oben als
„unveröffentlicht“ geführten Funktionen; die Überschriften nennen den Stand am Tag der Prüfung.

- Tag `v0.41.0` auf Merge `8b303d2` (PR #34).
  [CI main 52937931265](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/52937931265) und
  [CI Tag 52942666344](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/52942666344) auf Ubuntu und macOS erfolgreich.
- Paket und Prüfsumme stammen aus dem macOS-Artefakt des main-Laufs auf demselben Commit. Nach der
  Veröffentlichung öffentlich heruntergeladen, Prüfsumme bestätigt:
  `bd1d82a11ecd471608ef052dd568f0eb3a1bd64a70966af7f465be96fb34233c`.
- Tag und Release hat der Betreiber über die GitHub-Oberfläche angelegt; kein Tag umgeschrieben.
- Vor dem Release live geprüft wurden die Funktionen mit den Testpaketen. Das installierte Paket
  0.41.0 läuft in Claude Desktop unter macOS; Lesen, Asset-Anlage und Verknüpfung sind damit belegt
  ([Dienste](#bestandsübernahme-teil-2-dienste-live-31122026)). Nicht geprüft: der
  Aktualisierungsvorgang selbst.
