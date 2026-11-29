# Modulare Produktgrenze – Fundament 0.23

Nutzerauftrag: herstellerunabhängiger, leicht erweiterbarer KIX-MCP-Server. Audit-/Analyse-
Skills, Kali, Monitoring, Deployment, Dateisystemsammlung und ERP sind eigenständige
Anwendungen und liefern ausschließlich Integrationsszenarien. Keine externe Projektlogik
als zukünftige Produktvoraussetzung. Nutzer hat die empfohlene Reihenfolge zur Umsetzung
freigegeben; Routine-Entwurfs-/Planfreigabeschleifen entfallen gemäß Autonomievorgabe.

## Diese unabhängig veröffentlichbare erste Etappe

1. Produktgrenze und Reihenfolge dokumentieren; README nicht mehr um den Systemanalyse-
   Ablauf zentrieren. Historische 0.20–0.22-Nachweise erhalten, ausdrücklich Beispiele/
   auslaufende Kompatibilität, keine neue allgemeine Produktverpflichtung.
2. Gemeinsame Basis aus Seed und Ticket-Modulen extrahieren: striktes eingefrorenes
   Pydantic-Modell, private Dateihilfen, sichere CLI-Argumentfehler, lazy Reader-Konfiguration,
   HTTPS-/Session-Lebenszyklus. Fachmodule nutzen diese Basis direkt.
3. Keine KIX-API-/Tool-Signatur-/Ausgabe-/Freigabe-/Dateiformatänderung. Alte Seed-Importpfade
   als Re-Exports erhalten. Gespeicherte Pläne/Digests/TTL/Pending dürfen sich nicht ändern.

Neue neutrale Dateien: models/base.py, local_files.py, cli.py, tools/common.py,
api/session.py. Kein Plugin-Framework, Microservice, neue Abhängigkeit oder Live-KIX-Aufruf.
Ticketclient bleibt Ticketclient; unabhängige Clients erben SessionClient statt Ticketmethoden.
Alte Seed-Funktionsnamen und historische Fehlermeldungen bleiben zunächst kompatibel.

## Bewusst nachfolgende Etappen in derselben Reihenfolge

- Quellen-/Importabhängigkeiten aus Asset-Provenienz lösen; Systemanalyse-YAML-Adapter aus
  normalem Produktpaket ausgliedern, neutrale Erweiterungsschnittstelle ohne Producerliste.
  Kein abruptes Entfernen vorhandener CLI-/Planunterstützung. PyYAML zunächst Legacy-Abhängigkeit.
- Funktionsmodule konfigurierbar registrieren, ohne Tool-Namen oder Rechte zu erweitern.
- Kundenkontexte getrennt konfigurieren und Isolation/Zuordnung mit synthetischen Daten prüfen.
  Organisationsfilter ist keine Berechtigungsgrenze, keine automatischen Kunden-Zuordnungen.
- Lokale MCPB-Distribution mit getrennten Konfigurations-/Datenpfaden entwickeln und testen.
- Remote-HTTP-Konnektor als separaten Betriebsmodus entwerfen: Clientauth, Benutzerbindung,
  Betreiberfreigabe, Erreichbarkeit. Keine neue Veröffentlichung/Exposition durch diesen Auftrag.

## Abnahme

Architekturtests verbieten direkte Seed-Abhängigkeiten allgemeiner Writer-/Modellmodule und
Ticketclient-Abhängigkeiten unabhängiger Domänen. Session-Tests prüfen Auth/GET/Logout über
MockTransport, TLS/Timeout/no-redirect/no-env-proxy bleiben unverändert. Bestehende vollständige
Suite einschließlich STDIO und Legacy-Digest-Test muss bestehen; 100 % Coverage und Build.
Unabhängiges Review, Commit/Push/Tag/CI und Nachweis gemäß Dauerfreigabe.
