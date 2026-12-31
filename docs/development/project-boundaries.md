# Produktgrenze und Modularisierung

Stand: 29.11.2026, nach getrennten Recherchekontexten0.26. Dieses Dokument beschreibt das Produkt;
ältere anwendungsspezifische Roadmaps sind historische Integrationsnachweise.

## Produkt und eigenständige Anwendungen

kix-mcp-server stellt belegte KIX-Funktionen über MCP bereit. Er führt keine Netzwerkscans,
Systemanalyse, Monitoring-Auswertung, Deployment-Orchestrierung, Dateisystemsammlung oder
ERP-Synchronisation aus. Audit-/Systemanalyse-Skills, Kali-MCP, Prometheus, Ansible,
Terraform und kivitendo sind Beispiele unabhängiger Anwendungen und keine Voraussetzungen.
KIX-Tools erhalten validierte KIX-bezogene Argumente; externe Formate, Feldzuordnungen,
fachliche Priorität und Konfliktentscheidung liegen beim jeweiligen Anwenderprojekt.
GitLab ist eine mögliche Nachweisablage, keine Produktabhängigkeit. Ebenso ist die
Masterdatenentscheidung eines konkreten Workflows keine globale Produktvorgabe.

Beispiele dürfen Anforderungen und Testlücken aufzeigen. Sie definieren weder die zulässige
Producerliste noch ein allgemeines Datenmodell für Kontakte, ERP oder alle Assetklassen.
Offenheit bedeutet dabei keine beliebigen API-Routen/Rohpatches: dokumentierte Verträge,
Validierung, minimale Feldausgabe und unabhängige Schreibfreigaben bleiben verbindlich.

## Zielstruktur und vorhandener Stand

Ein Prozess und ein Python-Paket als schlanke Basis; kein verteiltes System oder eigenes
Plugin-Framework. Bestehende Schichten und Domänen bleiben, gemeinsame Infrastruktur
liegt außerhalb fachlicher Module:

| Teil | Aufgabe | Stand0.26 |
| --- | --- | --- |
| api/session.py, auth, config | HTTPS, Sessions, Credentials, Fehler | Aus Ticketclient extrahiert |
| models/base.py, local_files.py, cli.py | Strikte Modelle, private Dateien, sichere Argumentfehler | Gemeinsame Basis |
| tools/common.py | Lazy Reader-Konfiguration | Aus Tickettools extrahiert |
| Ticket/Asset/Kontakt/Organisation/FAQ/Link | Eigene KIX-Fachfunktionen | Vorhanden; Clients unabhängiger |
| writes | Vorschau/Freigabe/Pending/Rückprüfung | Unverändert geschützt; nutzt neutrale Basis |
| server.py/modules.py | Komposition und Transport | Feste erlaubte, explizit auswählbare Toolmodule |
| cmdb_profile.py, cmdb_cli.py | Gemeinsames CMDB-Profil und Einrichtungsprüfung | Import und Abgleich nach 0.41 entfernt |

Keine neuen KIX-Routen, Felder, Rechte oder Laufzeitabhängigkeiten. Tool-/CLI-Namen und
Wireformate bleiben erhalten; insbesondere Plan-Digests.

## Gestufte Umsetzung

1. **0.23 Fundament:** Produktgrenze klären und gemeinsame Seed-/Ticket-Infrastruktur lösen.
2. **Quellenneutralität:** generische Provenienz aus Importkette lösen; anwendungsspezifischen
   YAML-Adapter aus regulärer Distribution herauslösen. Vorher kompatiblen Ersatz für
   bestehende CLI-/Plananwender festlegen. Kein stilles Ignorieren alter Freigaben/Pending.
3. **Funktionsmodule0.25 umgesetzt:** [explizite Auswahl](../modules.md) registrierter Domänen und Schreibfunktionen;
   stabile Toolnamen und sichere Standardwerte. Toolausblendung ersetzt keine KIX-Rechte.
4. **Recherchekontexte0.26 umgesetzt:** [private Prozessprofile](../customer-contexts.md), zunächst
   ohne Geschäftsschreibpfade; keine Übertragung alter Pending in andere Kontexte.
   Organisation, Kontaktmitgliedschaft und Assetzuordnung nicht gleichsetzen. Explizite
   Datenbeziehungen und negative Zugriffstests; keine generische Mandantentrennung behaupten.
5. **Installation:** Zugänglichkeit unter macOS und Linux als verbindliches Ziel. Native
   STDIO-/CLI-Einrichtung auf beiden Plattformen dokumentieren und prüfen; Konfiguration
   und private Daten getrennt vom Installationsverzeichnis halten. Linux-Einstieg vor
   CMDB-Paketen A+B, Linux-Workbench separat. Details und Nachweisgrenzen in der
   [aktuellen Roadmap](../../ROADMAP.md). Plattform-/Update-/Secret-/STDIO-Prüfung nötig.
6. **Optional Remote:** Streamable HTTP mit eigenem Authentifizierungs-, Benutzer-/Profil-
   und Betreiberfreigabekonzept. Keine öffentliche Exposition oder globale Writeraktivierung
   durch Entwicklungsfreigabe. Der lokale Approval-CLI ist kein fertiger Remote-Freigabedienst.

Kundenkontext erfordert außerdem genauere funktionale Prüfung: Kontakte/Organisationen sind
aktuell lesend und minimal projiziert. Kontaktanlage, Dublettenbehandlung, ERP-IDs und
Kunden-Assetbeziehungen sind nicht pauschal implementiert oder für jede Installation belegt.
Organisationsfilter sind keine Sicherheitsgrenze. Kein frei vom Modell wählbares Fremdkonto.

## Entfernte Altteile

0.20–0.22 hatten die Produktgrenze überschritten: Import, Abgleich und YAML-Umwandlung waren auf ein
einzelnes Anwenderprojekt zugeschnitten. Sie wurden nach 0.41 zusammen mit dem Testdatengenerator und den
beiden früheren Einzelpaketen entfernt. Geblieben ist die Lesbarkeit alter Vorschläge mit
[Herkunftsangaben](source-neutrality.md). Historische Berichte belegen technische Pfade, keine Abnahme.

## Claude-Installation

Lokale .mcpb-Desktop-Erweiterung ist der erste geplante Installationsweg; der MCP-Server bleibt
clientneutral. Installation/Konfigurationsdialog und sensitive Felder sind in der
[Anthropic-Dokumentation](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
beschrieben. Python-/uv-Bereitstellung und bestehende Dateirechte müssen real getestet werden.
Ein benutzerdefinierter Remote-Konnektor nutzt dagegen Anthropics Cloud, auch bei Claude
Desktop; ein ausschließlich lokaler MCP-Endpunkt genügt nicht. Siehe
[Netzwerkanforderungen](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).
Beide Wege brauchen getrennte Betriebsprüfungen. Aktuell ist nur STDIO implementiert.
