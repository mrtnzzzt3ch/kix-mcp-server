# Claude-Desktop-Installation 0.27

## Ziel und Umfang

Ein installierbares lokales MCPB-Paket ersetzt für den ersten Rechercheeinsatz Git-Checkout,
JSON-Konfiguration und eigene Python-Installation. Menschen finden Einstieg, Betriebsgrenzen
und Fehlersuche ohne Release-Chronik vor der Haustür. Der reguläre STDIO-/CLI-Vertrag bleibt.
Der Entwickler-Werkzeugkasten wird entworfen; neue Import-/Export-Schreiboperationen gehören
nicht in diesen Installationsschritt.

## Entscheidung und Gegenargumente

MCPB 0.4 mit UV-Runtime und lokalem Core-Wheel. Belegt durch das offizielle Manifest-Schema
und die installierte Claude-Version 7.37095.0. Ein Binärpaket pro Architektur wäre offline
bequemer, vervielfacht aber Builds und Wartung. Ein Wrapper um den Checkout wäre kleiner,
lässt die gewünschte Installationsvereinfachung jedoch offen. Erstinstallation benötigt
Netzwerk für verwaltetes Python und gesperrte Python-Abhängigkeiten. Kein Offline-Installer.
Unterstützter Desktop-Zielhost zunächst macOS; Linux-CI ersetzt keinen Linux-GUI-Nachweis.
Remote-Konnektoren bleiben eine eigene Etappe mit HTTP-/Auth-/Betriebskonzept.

## Konfigurationsgrenze

Eigener Desktop-Einstieg mit grafischen Feldern API-URL, Login, sensibles Passwort und
technischer Kontextkennung. Ein festes Rechercheprofil verwendet die bestehenden Module,
keine neuen KIX-Endpunkte. Die vom Host übergebenen KIX_DESKTOP_-Variablen werden einmal
validiert und aus der Prozessumgebung entfernt. Leserwerte bleiben im Prozessspeicher;
keine zusätzliche reader.env, keine Datei im Installationspaket. Vom Host verwaltete
Zugangsdaten bleiben dessen Vertrauensgrenze. Keine Secrets in Argumenten oder Logs.

Der bestehende Recherchekontext erhält einen internen, einmal bindbaren Speicherprovider.
Nur dessen sechs erlaubte Leserwerte gelten; CWD-.env, geerbte KIX_-Werte, Writer/Seed und
alternative Kontexte sind keine Fallbacks. Keine öffentliche Umkonfigurations-/Genehmigungs-
MCP-Funktion. Geschäftsschreiben, FAQ-Artikel und Anhangsmetadaten bleiben in diesem Profil
gesperrt, Auth/Logout bleiben Nebenwirkungen. Kein lokaler Sandbox-/KIX-Tenantnachweis.
Normaler Dateikontext und unkonfigurierter Legacy-Start behalten ihr Verhalten.

## Paket und Nachweis

Allowlist: manifest.json, eigenes Runtime-pyproject/uv.lock, server/main.py, Core-Wheel.
Kein Beispieladapter, Entwicklungsabhängigkeiten, .env, Plan, Journal, Kundendatum oder Lizenzbehauptung.
Runtime-Abhängigkeiten anhand der Versionen des Projekt-Lockfiles beschränken, separat sperren.
MCPB-Struktur/Manifest mit fest gepinntem offiziellem Schema prüfen; echte extrahierte
STDIO-Discovery und server_info mit synthetischer GUI-Konfiguration ausführen. CI baut Paket
und lädt es als Artefakt hoch. Installation im Claude-GUI und realer KIX-Zugriff werden
getrennt ausgewiesen, solange nicht tatsächlich ausgeführt.

## Entwicklermodus: Nutzerbedarf und Begrenzung

Drei Aufgaben: Beispieldaten planen/einspielen; gezielte Imports/Exports; individuelle
Kundenanpassungen planen/umsetzen. Empfehlung: separates Betreiber-/Entwickler-Toolkit,
kein globaler Freigabeschalter und keine Kopplung an Audit/Kali/ERP. Vorhandenes Seed-CLI
weiterverwenden. Künftige Import/Export-Verträge brauchen Projektion, Herkunft, Schema,
Vorschau, Zieldatenbindung und Wiederholungsschutz. Anpassungen als explizite Profile und
Adapter; kein beliebig ausführbarer Code aus MCP oder KIX. Diese Funktionen sind ein
Entwurf, außer den bereits dokumentierten existierenden CLI-Bausteinen.
