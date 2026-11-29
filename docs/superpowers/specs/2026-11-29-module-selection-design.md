# Explizite KIX-Funktionsmodule0.25

Fortsetzung der vom Nutzer freigegebenen Modularisierung. Modulauswahl ist eine Produkt-
Komposition, keine Sicherheits-/Kunden-/API-Routengrenze. Keine neue KIX-Operation oder
Toolsignatur, kein Remote-Transport, keine Rechte-/Writer-/FAQ-/Anhangsaktivierung.
Routine-Spec-/Planfreigaben entfallen aufgrund ausdrücklicher Autonomie und Fortsetzungsauftrag.

## Auswahl und Komposition

15 feste Modulnamen: connection, tickets, ticket_attachments, ticket_history, assets,
contacts, organisations, ticket_asset_links, faq, faq_categories, ticket_create,
ticket_notes, ticket_states, asset_create, asset_update.
server_info bleibt immer vorhanden, ohne Konfigurations-/Netzwerkzugriff wie bisher.
Ohne Auswahl exakt bisherige39 Tools einschließlich Reihenfolge, Schemas und Annotationen.
Explizite leere Auswahl nur server_info. Explizite Liste aktiviert nur diese Module;
keine impliziten Abhängigkeiten oder automatische Schreib-/Kontextmodule.
Registry hat feste Pythonmodule/Toolnamen und importiert nur ausgewählte Toolmodule lazy.
Keine vom Nutzer gelieferten Pythonpfade, Entry-Points oder eigenen Pluginframeworks.
Gruppen werden in kanonischer Registryreihenfolge registriert, unabhängig von Eingabereihenfolge.

## Konfiguration

KIX_MCP_MODULES als JSON-Liste im Prozessenvironment; expliziter JSON-Parser und separate eingefrorene ModuleSettings
mit hide_input_in_errors. Keine .env/Secrets/KIX-Reader-Konfiguration beim Start lesen.
create_server(modules=tuple(...)) ist explizite Python-Test-/Kompositionsoption mit Vorrang
vor Environment. Unbekannte/duplizierte/nichtstring Namen und >15 Einträge verwerfen; kein
Wildcard/CSV/Fallback nach Fehler. ModuleConfigurationError ohne Rohwerte; main gibt bereinigte
Fehlermeldung nur an STDERR aus und endet mit2 ohne Traceback/STDOUT oder Transportstart.
.env.example erklärt die separate Prozesseinstellung, enthält keine wirkungslose aktive Zeile.
Änderung benötigt Prozessneustart, bestehende Server bleiben unverändert.

## Grenzen

Writer-Module müssen ausdrücklich ausgewählt werden, wenn eine explizite Liste genutzt wird;
deren bestehende Gates/Approval bleiben unabhängig. Deaktivierte Tools fehlen in Discovery
und Lookup/Call; kein versteckter aufrufbarer Registrierungseintrag.
Querverweise bleiben Teil gewählter Tools: contacts kann expliziten Ticketkontakt lesen,
organisations Kontaktmitgliedschaften, ticket_asset_links beide Objekttypen. connection prüft
unverändert fünf feste Sammlungen auch ohne deren Recherchemodule. Tickets lösen belegte
Metadaten weiter auf. Dies ist keine HTTP-Firewall, Leistungs-/Rechtegrenze oder Tenantisolation.
Direkte CLI-/Python-Aufrufe werden durch MCP-Modulauswahl nicht gesperrt; bisherige eigene
Schreibfreigaben schützen sie weiter. Kein Benutzerprofil oder dynamischer Kontextwechsel.
server_info bleibt unverändert; aktive Werkzeugmenge ist über MCP-Discovery sichtbar.

## Abnahme

Default39 Discovery-/STDIO-/Annotationenverträge unverändert. Jedes Modul separat, reine
Diagnose, lesendes Asset-/Ticketprofil ohne Writes, unbekannter Call und beibehaltene Gates
über MCP testen. Environment-/Pythonpriorität, invalid/duplicates/malformed/Null/Typfehler
und redigierte Fehler vor Transport prüfen. Echter STDIO-Prozess mit Profil und Calls;
frischer Importprozess weist nur Diagnosetoolmodule und keine ownAPI-/Seed-/Adapterimporte
bei leerem Profil nach. Registry-/Typnamensätze identisch, keine unkontrollierten Imports.
Locked Sync, Ruff, volle100%-Coverage, beide Builds/Paketgrenzen und unabhängiges Review.
Veröffentlichung0.25.0, main/tag-CI und Ergebnisnachtrag gemäß Dauerfreigabe.
Legacy-Beispiel0.1.1 wird nur wegen Host-Kompatibilität bis<0.26 erweitert und erneut getestet;
keine Änderung seiner YAML-Konvertierung. Kundenkontexte/MCPB/Remote folgen separat.
