# Kompatibilitäts- und Nachweismatrix

Stand: 29.11.2026. Unterstützungsziel sind KIX 18 Start und Pro. Getestet wurde eine
KIX-18.38.0.0-Installation; eine unabhängige Vergleichsprüfung beider Editionen fehlt.
Ein öffentlicher Backend-Vertrag belegt weder identischen Lieferumfang noch konfigurierte
Rollen, Plugins, Seiteneffekte oder Daten auf jeder Installation.

## Betrieb des MCP-Servers

| Umgebung | Nachweis |
| --- | --- |
| Python 3.13, uv, STDIO | Automatische Tests einschließlich echtem Prozess |
| Ubuntu/macOS | GitHub Actions: locked Sync, Ruff, Tests, Build |
| Claude Desktop/macOS | Nutzerbestätigte Ticket-Recherche; kein Nachweis aller 39 Werkzeuge in jedem Client |
| Andere MCP-Clients | Protokoll-/Discovery-Tests; keine pauschale Client-Matrix |
| HTTP-/Remote-MCP-Transport | Nicht implementiert |
| Recherchekontexte0.26 | Konfigurations-/Prozess-/Dateigrenzen und synthetische Kundenbeziehungen geprüft; keine reale KIX-Tenant-/Kundenrechteprüfung; POSIX/macOS/Linux |
| Funktionsmodule0.25 | Default39 unverändert; Einzelmodule/Teilprofile/Fehler/Gates sowie echte STDIO- und Diagnose-Importprozesse getestet |
| Quellenneutralität0.24 | Neutraler Mock-Schreibpfad, Legacy-Digests; getrennte Core-/Beispielartefakte und Core-Runtime ohne Adapter |
| Modulares Fundament0.23 | Seed-/Ticket-Infrastruktur neutral extrahiert; Tool-/Planverträge unverändert; Quellenadapter noch Legacy |
| CMDB-Delta-Vorschau 0.22 | Mock-End-to-End mit vorhandener Approval-/Execute-Kette; kein positiver Live-Vorschauversuch bei deaktivierten Writer-Schaltern |
| CMDB-Eingang 0.20 / Systemanalyse-Brücke 0.21 | JSON-/YAML-/Datei-/CLI-Prüfungen; expliziter lesender Abgleich technisch live bestätigt, echter Skill-Pilot offen |

## KIX-Funktionen

Alle aufgeführten Funktionen besitzen synthetische Tests. „Live“ bezeichnet ausschließlich
die im [Integrationsnachweis](integration-validation.md) protokollierten begrenzten Proben.

| Bereich | Öffentlicher Vertrag | Live an 18.38.0.0 | KIX Start separat | KIX Pro separat |
| --- | --- | --- | --- | --- |
| Tickets, Artikel, Historie, Zeitleiste | Belegt | Positive Kernabläufe | Ungeprüft | Ungeprüft |
| Zeit-/Besitzer-/Verantwortlichenfilter | Belegt | Positive/negative Proben | Ungeprüft | Ungeprüft |
| Ticketkontakt-/Organisationsfilter | Belegt | Kontakt positiv/negativ; Organisation negativ | Ungeprüft | Ungeprüft |
| Asset-Liste, Suche, Details, Attribute | Belegt | Positive Proben | Ungeprüft | Ungeprüft |
| Kontakte und expliziter Ticketkontakt | Belegt | Positive Kernabläufe | Ungeprüft | Ungeprüft |
| Organisationen und Kontaktmitgliedschaft | Belegt | Primärzuordnung positiv; weitere Mitgliedschaften ohne positive Live-Seite | Ungeprüft | Ungeprüft |
| Ticket–Asset-Links | Belegt | Beide Richtungen leer; positive Zielauflösung offen | Ungeprüft | Ungeprüft |
| FAQ-Kategorien | Belegt | Liste und Einzelabruf positiv | Ungeprüft | Ungeprüft |
| FAQ-Artikel | Belegt; GET kann Nummern ergänzen | Liste/negative Suche leer; positiver Inhalt offen; dauerhaft aus | Ungeprüft | Ungeprüft |
| Ticket-Anhangsmetadaten | Belegt; GET kann Metadaten migrieren | Kein GET; dauerhaft aus | Ungeprüft | Ungeprüft |
| Ticketanlage, Notiz, Statusänderung | Belegt, lokal freigabegebunden | Gesondert freigegebene Piloten | Ungeprüft | Ungeprüft |
| Asset-Anlage/-Änderung | Belegt, lokal freigabegebunden | Gesondert freigegebener Pilot | Ungeprüft | Ungeprüft |
| Verbundene Diagnose | Fünf feste belegte Sammlungen | Fünf Endpunkte bestätigt; kein vollständiger Rechtenachweis | Ungeprüft | Ungeprüft |

API-Belege mit Quellstand und Einschränkungen: [kix-api-analysis.md](kix-api-analysis.md).
Ältere/neue KIX-Versionen, weitere Daten-/Rollen-/Plugin-Konstellationen und Lastverhalten
sind nicht durch diese Matrix abgedeckt. Es gibt keine behauptete vollständige
Start-/Pro-Zertifizierung. Die Übersicht schließt die Dokumentationslücke; die fehlenden
Editionsprüfungen bleiben ausdrücklich offen.

## Desktop-Paket 0.27.1: erster Betreiberpilot

Am 29.11.2026 bestätigt der Nutzer Installation und Betrieb über Claude Desktop an der
bisherigen KIX-Testinstanz. Anmeldung/fünf Listenproben und je ein Ticket-/Asset-Einzelabruf
sind erfolgreich; Listen-/Detailidentitäten und gemeinsame Felder passen. Das ist kein
separater KIX-Start-/Pro-Vergleich und kein Windows-/Linux-Desktop-Nachweis. Weitere
Objektdetails und erfolgreiche Session-Bereinigung sind damit nicht belegt.
[Prüfquelle und Grenzen](integration-validation.md).

## Writer-Paket 0.28.0

Elf separate Tools, Profil-/Speicher-/Freigabegrenzen und bestehende Geschäftsabläufe
mit synthetischen Mocks geprüft. Beide Pakete mit echtem entpacktem STDIO-Prozess;
Writer-Helfer in einem tatsächlichen Terminal-Pseudogerät offline eingerichtet.
Kein neuer Claude-GUI-/KIX-Schreibnachweis und keine neue Editions-/Windows-Garantie.
Das Recherchepaket 0.27.1 bleibt als bestehendes Release unverändert.
[Einrichtung und Nachweisgrenzen](writer-package.md).

## Gemeinsamer Paketdialog 0.30

Normaler macOS-MCPB-Build enthält Recherche und optionale kontrollierte Schreibtools in
einem STDIO-Prozess. Getrennte gebundene Settings-Quellen; keine automatische Konto-
übernahme. Statische Felder gemäß MCPB-Schema 0.4; keine dynamischen Auswahllisten,
Gruppierungs-/Sichtbarkeitslogik oder Verbindungsbuttons zugesichert. Default ist lesend.

Synthetische Tests prüfen getrennte Auth-Payloads, fehlerhafte Einzeloperationen, Experten-
profilgrenzen, alte Workspace-/Planbindungen, Snapshot-/Quelldateiänderungen und review-only
Helfer. Entpacktes Paket startet als echter STDIO-Prozess außerhalb des Checkouts; der
installierte Helfer wird im TTY geprüft. Keine neue Claude-GUI-/KIX-Live-Bestätigung für
0.30; der 0.29-Notizpilot ist kein Nachweis des neuen Formular-/Updatewegs. Keine zusätzliche
Windows-, Mehrbenutzer-, Remote- oder Editionszusage.


Nachtrag zum Betreiberpilot 0.30: Der tatsächliche Claude-Update-/Formularweg, deaktivierter
Standard, Aktivierung nur interner Notizen über vorhandenes Profil und erfolgreiche
Vorschlagsvorbereitung sind vom Betreiber bestätigt. Keine Ausführung der neuen Notiz.
Der Weg mit ausschließlich manuell eingegebenen Policyfeldern bleibt ungeprüft.
Codex wurde anschließend gesondert lesend geprüft, siehe unten. Details im [Integrationsnachweis](integration-validation.md).


## Codex-STDIO-Pilot 0.30.0

Betreiber bestätigt: eigener privater Recherchekontext, Core-Installation außerhalb des
Claude-Erweiterungsordners, lokale Diagnose und Write-Sperre korrekt, fünf feste
Endpunktproben HTTP 200, begrenzte Ticket-/Assetseiten ohne Fehler. Registrierung der
vorhandenen CLI über vollständigen Pfad nötig; codex war nicht im Terminal-PATH.
Keine Schreibtools, Shell-Ersatzabrufe oder weiteren Konfigurationsänderungen im Tooltest.
[Anleitung](codex-read-pilot.md). Kein Nachweis eigenständiger Installation ohne Checkout,
von Codex-Schreibbetrieb, Windows, allen Tools/Editionen oder Kundentrennung.


## CMDB-Struktur und native Runtime0.31

main-Commit `4d8ee0e`: Ubuntu und macOS einschließlich isolierter Core-Installation ohne
Dev-/Adapterpaket, echter STDIO-Discovery/Aufrufe und unabhängiger synthetischer Asset-
CLI-Freigabe erfolgreich. Neue Kataloge und Schemapolicy sind lokale Opt-ins, keine
zusätzlichen KIX-Rechte. Vorschlagsprüfung ersetzt keine lokale Einzelfreigabe.
[CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47149339180),
[native Anleitung](native-installation.md). Kein Live-Katalog-/Writer- oder GUI-Nachweis.


## Lesende Asset-Identifikation0.32

Commit `60d9008`: Ubuntu und macOS einschließlich installiertem Core ohne Dev-/Adapter-
Paket, echter STDIO-Identifikation und bestehender synthetischer CLI-Freigabe erfolgreich.
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47166513295).
Searchable-Flag ist eine Backenddeklaration; keine universelle Editions-/Suchverfügbarkeit,
Identitäts-/Vollständigkeitszusage oder Live-Abnahme. [Vertrag](asset-identification.md).


## Einzelne GeneralCatalog-Werte0.33

Commit `dc8ae54`: Ubuntu und macOS einschließlich installiertem Core ohne Dev-/Adapter-
Paket, echter STDIO-Auswahlabfrage/-Vorbereitung und separater synthetischer CLI-Freigabe
sowie Textplan erfolgreich. [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183120973).
Nur einzelne GeneralCatalog-Blätter unter einfachen Dummy-Gruppen, explizite Reader-/
Writer-Katalogbindungen. Keine allgemeine Dropdown-/Referenz-/Editions- oder GUI-Garantie.
[Vertrag und Grenzen](asset-catalog-selections.md); keine produktive Geschäftsoperation.
