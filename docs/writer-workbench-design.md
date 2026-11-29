# So soll das Writer-Paket bedienbar werden

**Ursprünglicher Entwurf für 0.28.** Die Umsetzung und aktuelle Bedienung stehen unter
[KIX Änderungen](writer-package.md). Der frühere Recherche-Live-Pilot bestätigt weiterhin 0.27.1,
keinen neuen Writer-Live-Pilot.
Die [heutige Writer-Einrichtung](write-setup.md) ist weiterhin der funktionierende Weg.

## Der geplante Ablauf

1. **KIX Änderungen installieren.** Zusätzlich zu KIX Recherche; die Tools heißen
   unterschiedlich. Lesen und Schreiben verwenden jeweils ihr eigenes Konto.
2. **Profil einrichten.** Der Betreiber wählt im lokalen Helfer API-Adresse, Writer-Login,
   benötigte Funktionen und geprüfte KIX-IDs/Felder. Keine JSON-Handarbeit im Normalablauf.
   Ein bereits geprüftes Betreiberprofil lässt sich im Paketdialog auswählen.
3. **Passwort lokal eintragen.** Nur im sensiblen Feld des Paketdialogs. Keine Passwortdatei,
   kein Passwort im Profil, keine Zugangsdaten im Chat. Claude neu starten nach Änderung.
4. **Claude bereitet die Änderung vor.** Noch keine genehmigte Geschäftsänderung.
5. **KIX Freigabe per Doppelklick öffnen.** Der lokale Helfer zeigt in einem Terminalfenster
   Ziel, Konto, Änderungen und den vollständigen gespeicherten Vorschlag. Selbst prüfen
   und bei passendem Inhalt genau diesen Vorschlag freigeben. Der Helfer kontaktiert KIX nicht.
6. **Claude führt denselben Plan aus.** Bestehende Frist, Zielprüfung, Pending-Schutz und
   Rückprüfung bleiben erhalten. Unklarer Ausgang bedeutet Abgleich, nicht „noch einmal“.

Keine neue GUI-Abhängigkeit, kein Checkout und keine selbst zusammengesetzte approve-Zeile.
Ein Terminalfenster bleibt zunächst Teil der Bedienung. Eine vollständig native Freigabe-App
wäre komfortabler, würde aber eine weitere Installations-/Updatekette mitbringen.

## Drei Entscheidungen, die Überraschungen verhindern

**Getrennte Tools:** Der Writer soll nur seine zehn bestehenden Prepare-/Execute-Werkzeuge
und `kix_writer_info` anbieten. Keine zweite Ticket-/Asset-Suche und kein zweites server_info.
Interne Zielabfragen gehören weiterhin zur Schreibprüfung; sie nutzen das Schreibkonto.

**Eine dauerhafte Ablage:** Vorschläge, Freigaben und unklare Ergebnisse liegen privat unter
`~/Library/Application Support/kix-mcp-server/workbench/`. Ein Paketupdate erzeugt keinen
neuen leeren Journalordner. Gleiche lokale API-Ziele teilen ihre bestehenden Zielsperren.

**Ein Profil ist noch keine Freigabe:** Profile legen fest, welche Operation überhaupt
zulässig wäre. Erst der unabhängig gelesene einzelne Vorschlag wird genehmigt. Nicht
freigegebene Funktionen bleiben vor der Anmeldung blockiert. Fehlende IDs werden nicht erraten.

## Grenzen, die sichtbar bleiben müssen

Die korrekten KIX-IDs, Klassen und Rollen muss ein Betreiber einmal prüfen. Ein Installer
kann das nicht ohne weitere API-Verträge/Rechte zuverlässig für jede Installation erledigen.
Alte Writer müssen vor dem Umstieg gestoppt und ihre unklaren Ergebnisse im bisherigen
Verzeichnis geklärt werden. Unbekannte alte Ablagen lassen sich nicht pauschal finden.

Der lokale Helfer schützt den normalen Freigabeweg; er ist keine Sandbox gegen zusätzliche
Shell-/Datei-/UI-Steuerung desselben Benutzers. Ein Agent mit solchen Rechten hat bereits
eine andere Vertrauensgrenze überschritten. Geheimnisse können zudem in erweiterten
Hostdetails sichtbar sein; sensible Eingabefelder sind keine Screenshot-Sperre.

## Was wir dafür bauen müssen

1. Dauerhafte Ablage und rückwärtskompatible Bindung der Vorschläge.
2. Isoliertes Writer-Profil mit verständlicher Offline-Einrichtung.
3. Lokaler Prüfhelfer ohne MCP-/HTTP-Genehmigungsfunktion.
4. Eigenes Paket, gemeinsame Installation prüfen, Anleitung und begrenzten Live-Pilot.

Neue KIX-Schreibfunktionen, allgemeine Imports/Exports und weitere Testdatengeneratoren
kommen dadurch nicht automatisch hinzu. Sie können später denselben Werkzeugkasten nutzen.

Technik: [Architekturentwurf](superpowers/specs/2026-11-29-writer-workbench-design.md) und
[Umsetzungsplan](superpowers/plans/2026-11-29-writer-workbench.md).
