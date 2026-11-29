# Gemeinsames Paket 0.30 – Umsetzungsplan

Umsetzung nativ im bestehenden Repository; Nutzer hat den geprüften Formularentwurf und
Umsetzung beauftragt. Kein neuer Webdienst, keine neue Geschäftsoperation, keine Live-Writes.

## Ziel und Grenzen

Ein normales MCPB mit vorhandenem Namen kix-mcp-server (Update des Recherchepakets).
Lesekonto unverändert erforderlich, separater optionaler Writer mit je einem Schalter pro
Operation. Formularwerte werden strikt ausgewertet; Zahlenlisten CSV, Assetfeldprofile
als Klasse:Pfad,Pfad;Klasse:Pfad. Keine erfundenen dynamischen UI-Funktionen. Optional
bestehendes privates Betreiberprofil statt manueller Policyfelder; die Checkboxen begrenzen
weiterhin die Operationen, niemals Aktivierung allein durch Dateiauswahl.

Leser-/Writer-Einstellungen werden nach konkretem Settings-Typ getrennt geroutet; keine
Fallbacks auf Umgebungsvariablen, dotenv, andere Konten. Fehlerhafte Writer-Konfiguration
wird lokal redigiert gemeldet und blockiert betroffene Operationen, nicht Recherche.
Dialog erzeugt getrennte private Policy-Snapshots außerhalb des Pakets. Alte Profile,
Workspaceidentität, Pläne und Freigaben nicht überschreiben/löschen. Identische Policies
behalten ihren vorhandenen Digest; Änderungen invalidieren alte Pläne wie bisher.

Helfer für Dialogprofile nur Review/Abschluss, keine zweite Einrichtungsquelle. Keine
Secrets in Policy/Launcher/Diagnose/Fehler. Kein Netzwerk beim Start oder Diagnose.
Bestehender separater Writer und Legacy-CLIs bleiben als Kompatibilitätswege im Code;
normaler Build/Release enthält nur das gemeinsame Paket.

## Aufgaben

- [x] RED/GREEN: Formularparser, CSV/Assetfelder/Booleans, getrennte Zugangsdaten,
  Expertenprofil, deaktivierte/fehlerhafte Einzeloperationen und statische Diagnose.
- [x] RED/GREEN: kombinierter Settings-Router und modularer STDIO-Einstieg,
  getrennte Mock-Lese-/Schreibrequests und Freigabegrenzen.
- [x] RED/GREEN: private Snapshotpersistenz, keine Änderung alter Profile/Journale,
  Bindung/Rechte/Symlink-/Manipulationsschutz und review-only Helfer.
- [x] Ein Manifest und normaler Paketbuild/-check mit echter extrahierter STDIO-Ausführung;
  Defaults ohne Writer und Writer-Dialog mit synthetischen Daten prüfen.
- [x] Menschenlesbare Installation, vollständige Feldübersicht, Update-/Rückweg,
  Rollen- und Profilgrenzen, keine Behauptung bestandener Claude-GUI-Prüfung.
- [x] Pflichtprüfungen, unabhängiger Review, main/Tag/Push/CI, Release und Nachweise.

## Ausführungsnachweise

- Separate Feature-Branch im vorhandenen Checkout, keine weiteren Arbeitsverzeichnisse.
- RED: neue Parser-/Kombinationstests scheiterten zunächst an fehlenden Modulen.
- GREEN: Formularparser, getrennter Settings-Router, kombinierter MCP-Server und
  private Snapshot-/Helfergrenzen implementiert. Kein neuer Laufzeit-Dependency.
- Regressionen: Zielstatus-Tippfehler blockiert keine Notizen; Leser-Auth-Payload nur mit
  Lesekonto; Writer-Auth nur mit Schreibkonto. Bestehender freigegebener synthetischer
  Plan überlebt unveränderte Profile/Workspace beim kombinierten Update.
- Unabhängiger Gesamt- und Nachreview ohne verbleibende Blocker. Kleine Dokupräzisierung
  übernommen: Writer-Assetfelder aktivieren keine erweiterten Leserfelder oder Kontakt-E-Mails.
- Explizite Prüfgrenze: keine echte Claude-Dialoginstallation, keine echten KIX-Aufrufe,
  keine Änderungen privater vorhandener Betreiberprofile/Journale.

- Abschluss: 1356 Tests/100% Statement-/Branch-Coverage, Builds, Paket-/Runtimeprüfungen grün.
  Commit historical-commit, Tag v0.30.0, main-CI 46298004810 und Tag-CI 46298004761 erfolgreich.
  Release mit genau einem gemeinsamen MCPB samt Prüfsumme veröffentlicht. Tatsächlicher
  Claude-Formular-/Updatepilot bleibt separat offen.
