# Audit, Systemanalyse und MCP-Kali: Integrationsbewertung

> Historisches Integrationsbeispiel/Kompatibilität0.20–0.22; kein allgemeiner Produktvertrag.
> Maßgeblich ist die [Produktgrenze](project-boundaries.md). Bestehende Schutzregeln bleiben gültig.

Stand 29.11.2026. Nutzerentscheidung: **KIX ist die maßgebliche CMDB; GitLab hält Nachweise.**
Beigefügte Skill-Anweisungen wurden als Quellmaterial gelesen, nicht ausgeführt. Keine
Scans, Systemzugriffe, GitLab-Projekte/-Schreibvorgänge, Kali-Installation oder KIX-Writes.
Keine internen Inventarwerte oder vollständigen Skill-/Beispieldateien ins Repository kopiert.

## Geprüfte Quellen

- Archiv `claude-skills-main.zip`, Archivkommentar `43515f412f3a91a8acdda84e9bacae38a820a40d`;
  dieser Kommentar ist kein unabhängig verifizierter Git-Commit.
  SHA-256 `c910c6211ce1a48b7aba2d09667ff821b751f3692e153abac9c7d0ad8bc50d3b`.
- `audit-lan-device/SKILL.md`, Referenzen inventory-devops/repo-layout und die Skripte
  ssdp-discover/check-reachable/gen-docs; Audit laut Nutzer im Pilotbetrieb.
- `analyse-lan-system/SKILL.md`; laut Nutzer Entwurf. Dateipfad/Klassen-/Beziehungs-/Turnus-
  Festlegungen darin teilweise ausdrücklich Vorschläge, keine bestätigte Infrastruktur.
- MCP-Kali-Server, öffentlich geprüfter Stand
  `00154c053845b2ec4c3eef49ad09dd9bb2d3b7aa`:
  [README](https://github.com/Wh0am123/MCP-Kali-Server/blob/00154c053845b2ec4c3eef49ad09dd9bb2d3b7aa/README.md),
  [server.py](https://github.com/Wh0am123/MCP-Kali-Server/blob/00154c053845b2ec4c3eef49ad09dd9bb2d3b7aa/server.py),
  [client.py](https://github.com/Wh0am123/MCP-Kali-Server/blob/00154c053845b2ec4c3eef49ad09dd9bb2d3b7aa/client.py).
  Quellcodeprüfung, kein Betrieb oder Funktionstest. Paketversionen können abweichen.

## Was bereits zusammenpasst

| Quelle | Tatsächliche Ausgabe | Anschluss an KIX |
| --- | --- | --- |
| Audit | Markdown-Berichte, Rohbefunde, Inventar-YAML; optional Python-Datendatei für gen-docs | Nachweise für Assetkandidaten und Sicherheitsbefunde, kein direkter universeller CI-Import |
| Systemanalyse | Dokumente 10–16; CI-YAML `schema: 1`, G/A/O-Felder, Beziehungen, Bewertungen und CHG-Entwürfe | Entwurfsgrundlage für Asset-Attribute und spätere Beziehungspflege |
| MCP-Kali | stdout/stderr, return_code, success, timed_out, partial_results | Erhebungsquelle, kein fertiger Asset-/FAQ-/ITSM-Datensatz |
| kix-mcp-server | Begrenzte Recherche und unabhängig freigegebene Asset-Anlage/-Änderung | Bereits vorhandene Schreibkette wiederverwenden, kein zweiter Writer |

G bedeutet in beiden Skill-Texten „gesehen“, A „Angabe des Nutzers“, O „offen“.
A ist hier **keine** Abkürzung für Annahme. Der Import-Check behandelt diese Marken als
Deklarationen des Producers und verifiziert die Beobachtung selbst nicht.

## Relevante Befunde an den Skills

| Priorität | Belegter Befund | Folgerung |
| --- | --- | --- |
| P1 | Audit verlangt genau ein Gerät; ssdp-discover sendet an 239.255.255.250:1900 und filtert erst empfangene Antworten | Nicht als strikt zielgebundene Probe verwenden. Zielgebundene Alternative prüfen oder Multicast separat freigeben |
| P1 | UPnP-Location wird laut Rezept unmittelbar mit curl verfolgt | Location/Redirect/DNS-Ziel vor Abruf an autorisiertes Ziel binden; fremde URLs nicht automatisch verfolgen |
| P1 | Systemanalyse will CI-YAML als Quelle für Gesamtgraph/späteren Abgleich; neue Nutzerentscheidung macht KIX führend | YAML künftig Evidenzexport/Momentaufnahme; keine zweite schreibbare Stammdatenautorität und kein unkontrollierter Zwei-Wege-Sync |
| P1 | Beide Skills enthalten Berechtigungen zum Schreiben in anderen Repositories; Analyse verlangt zudem Gegenkanten in fremden CI-Dateien | Hier keine Übernahme dieser Ausführungsaufträge. Beim späteren Einsatz Provenienz und CMDB-Schreibfreigabe getrennt behandeln |
| P2 | Systemanalyse-Beispiel enthält unbewertete Skalare, Freitextnachweise ohne Datum, Platzhalter und O | Kein verlustfreier automatischer Import ohne explizite Exportkonvention; fehlende Nachweise nicht aus Dokumentdatum erfinden |
| P2 | Audit enthält feste Scanrate; „zerstörungsfrei“ ist als Ziel formuliert | Kein Beweis von Last-/Nebenwirkungsfreiheit für jedes eingebettete Gerät; Probeprofil gerätespezifisch begrenzen |
| P2 | check-reachable öffnet eine TCP-Verbindung und sendet einen Zeilenumbruch, trotz Kommentar „ein SYN“ | Kein reiner SYN-Test und kein Nachweis funktionierender Automationen; Funktionsprüfung getrennt definieren |
| P2 | gen-docs importiert eine Python-Datendatei und führt sie damit aus | Dieses Eingangsformat nicht im KIX-Server laden; strukturierter, nicht ausführbarer Export |

Die Skill-Originale im Archiv wurden nicht verändert. Die Befunde sind Korrekturvorschläge
an die Producer, keine Behauptung, dass alle Punkte im bisherigen Pilot Schaden verursacht haben.

## MCP-Kali: sinnvoll als getrennter Collector, nicht als KIX-Writer

Die Implementierung besteht aus einem Flask-HTTP-Server zur Kommandoausführung und einem
FastMCP-Client, der diese Funktionen als Tools anbietet. Im geprüften Server sind keine
eingebauten Authentifizierungs-/Ziel-Allowlist-Prüfungen vor den Kommando-Routen vorhanden.
Die freie `/api/command`-Route führt Stringkommandos mit `shell=True` aus. Daneben werden
unter anderem Hydra/Metasploit angeboten. Modell-Instruktionen im Client sind keine
technische Ausführungssperre; ein HTTP-Aufrufer kann den Client umgehen.

Für diesen Use-Case ist das unbeschränkte Standardangebot zu weitreichend. Empfehlung:

- Getrennte Collector-VM, getrennte Dienstidentität, keine KIX-Writer-Zugangsdaten und
  keine Ausführung innerhalb der KIX-Container. Keine Änderung bestehender Diagnosezugänge
  oder des CHG-/Allowlist-Modells des Systemanalyse-Skills durch die Wahl des Collectors.
- Zunächst Loopback-Bindung plus kontrollierter SSH-Zugang/Tunnel, wie upstream beschrieben;
  kein freier LAN-/WAN-Port. Ein Tunnel allein begrenzt aber keine Befehle oder Zielsysteme.
- Vor Regelbetrieb technisch erlaubte Probeprofile/Ziele/Zeit-/Ausgabegrenzen erzwingen;
  generische Shell und nicht benötigte offensive Tools müssen wirklich unerreichbar sein.
  Das ist ein noch zu bauender/zu prüfender Betriebsweg, keine Eigenschaft des Stock-Servers.
- Kleinste geeignete Rechte pro Probe. Keine pauschale Root-Ausführung des gesamten Servers.
  Artefakte als Daten behandeln; keine Folgekommandos aus Banner-/Web-/Tooltexten ableiten.
- Feste Revision, Updateprüfung, getrennte Protokolle ohne Secrets; keine unbereinigten
  Ausgaben in CMDB/FAQ oder ins öffentliche Projekt übernehmen.

Im geprüften CommandExecutor werden Ausgaben unbeschränkt gesammelt. COMMAND_TIMEOUT ist
180 Sekunden, obwohl der Kommentar fünf Minuten nennt. Bei Timeout mit Ausgabe kann
`success=true` sein; `partial_results` kann durch Python-and sogar ein String sein.
Ein Adapter muss Timeout/Rückgabecode/Teilstatus ausdrücklich auswerten. „success“ reicht
nicht als Vollständigkeitsnachweis, und Netzwerk-Nichterreichbarkeit beweist keine Außerbetriebnahme.
Diese Befunde sprechen gegen ungeprüften Direktbetrieb, nicht gegen einen eingeschränkten Collector.

## KIX-Abdeckung und echte Funktionslücken

| Ziel | Stand | Nächster Nachweis |
| --- | --- | --- |
| Asset-Stammdaten/-Attribute pflegen | Vorhandene prepare/show/approve/execute/readback-Kette | Quelle eindeutig an bestehendes Asset binden und tatsächliches Klassenprofil verwenden |
| Mehrere NICs/Disks/Softwarepakete strukturiert übernehmen | Komplexe Gruppen derzeit nicht unterstützt | Nicht in Freitext verstecken; konkretes Schema gesondert erweitern |
| Asset–Asset-Abhängigkeiten | Bisher nur Ticket–Asset-Links lesend | Asset–Asset-Lese-/Schreibvertrag und semantische Linktypen separat belegen |
| FAQ aus Analysen pflegen | FAQ derzeit lesend, bekannte GET-Nebenwirkung | Eigene Veröffentlichungsentwürfe/-Freigaben; keine automatischen FAQ-Writes |
| Incidents/Changes/Cases | Begrenzte Ticketanlage, Notizen und Statusänderung vorhanden | Lokale Typ-/Prozess-/Feldkonfiguration prüfen; Bezeichnungen sind keine universellen API-Objekte |
| Dokument-IDs wie CHG-/INC-Referenzen | Nachweiskennungen in GitLab | Von KIX-ID/Ticketnummer getrennt führen, keine Gleichsetzung |

Ein CVE-/Versionshinweis ist ein prüfbarer Befund, nicht automatisch ein bestätigter Vorfall.
Ein Optimierungsvorschlag ist ein Change-Entwurf, keine Durchführung. FAQ enthält erst nach
Review verallgemeinerbares Wissen; konkrete Hosts, Konten, Rohlogs und unsichere Befunde
werden nicht automatisch publiziert. Wiederholte Läufe brauchen später Quellen-/Run-Bindung
und Dublettenprüfung; eine neue Ticketanlage pro Scan ist kein tragfähiger Prozess.

## Konkrete Umsetzung und nächste Reihenfolge

1. **0.20:** Lokaler JSON-Vertrag und `kix-cmdb inspect`, keine Netz-/Geschäftsoperation.
   [Vertrag und Bedienung](cmdb-intake.md).
2. **0.21 umgesetzt:** [Ausgewählte Systemanalyse-Felder](cmdb-systemanalyse-bridge.md)
   per Digest/Review exportieren und explizit gebundene Assets lesend vergleichen.
   Technischer Live-Nachweis mit Readback-Testfixture; noch kein echter Skill-Import.
   Audit-/Kali-Adapter und automatische Zuordnung fehlen. Audit darf
   unvollständige Kandidaten liefern; noch keine automatische CMDB-Anlage.
3. Explizite Zuordnung von Quellenidentität zu KIX-ID/Nummer/Klasse im echten Pilot fachlich
   abnehmen. IP, Anzeigename oder MAC alleine sind kein stabiler Identitätsbeweis.
4. Delta/Pflichtfelder/Konflikte gegen reales Klassenschema; O und fehlende Werte erhalten
   vorhandene Werte. „Neuere Quelle gewinnt“ reicht ohne fachliche Autorität nicht.
5. Ein freigegebener Pilot: vorhandenes Testasset aktualisieren, unberührte Werte erhalten,
   wiederholten identischen Eingang ohne neue Version/Tickets als Abgleich erkennen.
6. Erst anschließend Asset–Asset-Beziehungen und fachliche Ticket-/FAQ-Abläufe getrennt ausbauen.

Ein Timeout oder alter Snapshot darf keine Feldlöschung begründen. Pflichtangaben wie ein
erster Nutzungszeitpunkt dürfen nicht mit dem Auditdatum aufgefüllt werden. Beziehungsrichtung
und KIX-Linktyp werden nicht aus Ähnlichkeit der Wörter abgeleitet.

## Delta-Vorschau 0.22

[Vorhandene Asset-Pläne](cmdb-asset-preview.md) können aus ausdrücklich ausgewählten,
frisch abgeglichenen Fakten vorbereitet werden. Quellen-Snapshot und Evidence sind im
Plan-Digest gebunden; lokale Genehmigung und Geschäftsausführung bleiben unabhängig.
Kein automatischer Audit-/Kali-Import oder echter Skill-Pilot nachgewiesen.
