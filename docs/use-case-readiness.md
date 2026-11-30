# Einsatzvorbereitung und offene Nachweise

Stand: 29.11.2026, nach Härtung 0.19.1, CMDB-Eingang 0.20 und Systemanalyse-Brücke 0.21 und Delta-Vorschau 0.22.
Die folgenden Anwendungen sind externe Test- und Anforderungsszenarien, keine
Bestandteile oder verpflichtende Entwicklungsreihenfolge des Servers. Maßgeblich ist die
[Produktgrenze](project-boundaries.md). Ziel ist die Abnahme allgemeiner KIX-Fähigkeiten.
Die Zahl der Werkzeuge und 100 % Coverage ersetzen diese Abnahme nicht.

## Erster Use-Case: audit → systemanalyse → CMDB

Vom Nutzer beschrieben: Zwei in Claude erstellte Skills bauen aufeinander auf.
`audit` untersucht Systeme im Netzwerk von außen ohne Zugang; `systemanalyse` untersucht
ein einzelnes System mit Zugang und soll dessen Aufbau verstehen. Die Ergebnisse sollen
zum Aufbau und zur Pflege der KIX-CMDB dienen. Die Skill-Dateien und Ausgabeformate
liegen seit 29.11.2026 vor und wurden einschließlich relevanter Referenzen/Skripte gelesen.
Audit ist laut Nutzer im Pilotbetrieb, Systemanalyse im Entwurf. [Auswertung](cmdb-skill-integration.md).
Nutzerentscheidung: KIX führt die CMDB, GitLab hält Nachweise. Der neue JSON-Exportvertrag
und Offline-Check sind implementiert. 0.21 ergänzt ausgewählten Systemanalyse-YAML-Export
mit strukturiertem Review und explizit gebundenen, lesenden Asset-Vergleich; Audit-/Kali-Adapter fehlen.
0.22 verbindet ausgewählte Deltas mit der [bestehenden Asset-Vorschau](cmdb-asset-preview.md),
inklusive frischer Prüfung und Provenienzbindung. Kein echter Skill-/Live-Schreibpilot daraus abgeleitet.

Daraus folgt die nächste Reihenfolge:

1. Systemanalyse-Adapter am echten CI-Entwurf samt Herkunftsreview anwenden; keine Python-
   Importausführung oder automatisches Parsen beliebiger Berichte. Lokalen JSON-Check verwenden.
2. Befunde mit Herkunft/Erfassungszeit getrennt von Annahmen behandeln. Außenbeobachtung ist
   kein Nachweis der vollständigen Hardware-/Softwarekonfiguration eines Systems.
3. Stabile Identifikation und Zuordnung zu bestehenden Assets prüfen; wechselnde Namen/IPs
   oder mehrere Treffer dürfen keine automatische Doppelanlage oder Überschreibung auslösen.
4. Tatsächliche Ausgabe auf ein vorhandenes KIX-Klassenschema und dessen freigegebene
   Feldprofile abbilden. Nur unterstützte Attribute übernehmen, keine Rohlogs/Zugangsdaten.
5. Bestehende Asset-Vorschau/Freigabe/Ausführung/Rückprüfung wiederverwenden. Fehlende
   Eigenschaften sind nicht automatisch Löschaufträge; Konflikte vor einer Änderung klären.
6. Ein vorhandenes synthetisches Beispiel beider Skills zuerst offline abnehmen; danach
   eine konkret freigegebene Live-Anlage oder Aktualisierung an einem benannten Testasset.

Diese Punkte sind die Prüffragen für den folgenden Integrationsentwurf, keine neue Freigabe
für Netzwerkscans, Systemzugriffe, KIX-Schreiboperationen oder Klassendefinitionsänderungen.
FAQ, Ticket-Anhänge und zusätzliche MCP-Transporte blockieren diesen CMDB-Ablauf nicht,
solange die tatsächlichen Skill-Verträge keine entsprechende Abhängigkeit zeigen.

## Priorität und Entscheidung

| Priorität | Lücke | Maßnahme | Abnahmekriterium |
| --- | --- | --- | --- |
| P0 | Zusammenspiel bisher überwiegend separat getestet | Gemeinsame synthetische MCP-Abläufe für Ticket, Kontakt, Organisation, Links und Asset | IDs bleiben gebunden, Zuordnungen getrennt, Seiten vollständig abgearbeitet, Rechtefehler sichtbar |
| P0 | Anhangs-Client prüft Aktivierung nicht selbst erneut | Schalter zusätzlich unmittelbar vor dem Metadaten-GET prüfen | Deaktivierung innerhalb einer offenen Session verhindert den GET |
| P0 | Ausgewählter Export/Abgleich technisch geprüft, echter Skill-Pilot offen | Reale Quellenidentität, Feldmapping und Herkunftsreview am ersten System abnehmen | Keine zweite CMDB in GitLab, kein ungeprüfter Schreibplan; technische Readback-Fixture ist kein echter Skill-Lauf |
| P1 | Positive Live-Beziehungen fehlen | Bereits vorhandene geeignete Objekte verwenden, sobald benötigt | Ticketorganisation/Links am echten Objekt erfolgreich aufgelöst; keine ungefragte Testdatenanlage |
| P1 | FAQ-Inhalte/Anhangsmetadaten ohne positiven Live-Nachweis | Gebündelte Legacy-Prüfung und gesonderte Aktivierungsentscheidung, falls der Ablauf diese Funktionen benötigt | Konkreter Live-Nachweis; synthetische Erfolge nicht als Ersatz ausgeben |
| P1 | Editionsnachweis bisher zu pauschal | Explizite [Kompatibilitätsmatrix](compatibility.md) | Vertrag, Mock-Nachweis und Live-Nachweis getrennt; ungeprüfte Editionen sichtbar |
| P2 | Breitere Live-Bestände, weitere Transporte und Lizenz | Nach tatsächlichem Bedarf bearbeiten | Kein allgemeiner Blocker für bereits belegte interne STDIO-Recherche |

Gegenargument zur vollständigen Abarbeitung jeder alten Roadmap-Zeile: Zusätzliche
Live-Daten, Rollen oder Schreibfunktionen können Aufwand und Seiteneffekte verursachen,
ohne den ersten Arbeitsablauf zu verbessern. Deshalb bleiben nicht benötigte Erweiterungen
und reine Nachweislücken getrennt. Kein Funktionsmangel wird aus einer leeren Testinstanz
abgeleitet; fehlende positive Belege werden ebenso wenig als erledigt markiert.

## Automatische fachübergreifende Regression

```sh
uv run --frozen pytest tests/test_research_workflows.py tests/test_attachments.py
```

Die autouse-Isolation entfernt reale KIX-Konfiguration und verhindert echte HTTP-Verbindungen.
Alle Antworten sind synthetisch; die Fixtures sind kein vollständiger KIX-Such-/Rechtesimulator.

Geprüfte Zusammenhänge:

- Ticketsuche mit Kontakt **und** direkter Ticketorganisation über mehrere Seiten;
  volle letzte Seite verlangt eine weitere Probe, `count` bleibt Seitengröße.
- Ticketorganisation unterscheidet sich absichtlich von der Kontakt-Primärorganisation.
  Mitgliedschaften werden seitenweise und getrennt von der Primärzuordnung aufgelöst.
- Zwei Linkdatensätze können dasselbe Asset beschreiben. Hin-/Rückrichtung bleibt technisch;
  Quelle und Ziel haben eigene Leseprüfungen, keine rekursive Expansion.
- 403/404 an Zielen bleiben `unavailable` samt ID; weder Kontaktprimärorganisation noch
  leere Ergebnisliste dienen als Ersatz. 401/500 und falsche Antwort-IDs brechen ab.
- Kategorie → positive FAQ-Suche → begrenzter Klartext unter ausschließlich synthetischem
  Opt-in. Trunkierung bleibt sichtbar; Script-/Bildabrufe und zusätzliche private Felder fehlen.
- Anhangs-Deaktivierung nach Sessionaufbau verhindert auch bei direktem Clientaufruf den GET.

Diese Prüfungen sichern Werkzeugverträge und ihre kombinierte Verwendung ab. Sie prüfen
nicht die fachliche Qualität einer frei formulierten Claude-Zusammenfassung oder Live-Rechte.

## Abnahme des ersten konkreten Ablaufs

1. **Aufgabe:** Eingabe, gewünschtes Ergebnis und Umfang festlegen. Nicht automatisch von
   „Ticketrecherche“ oder „Schreibvorgang“ ausgehen.
2. **Voraussetzungen:** Nur benötigte Tools, Rechte und Daten prüfen. Lesende Diagnose
   bestätigt Endpunkte, nicht sämtliche Objekt-/Funktionsrechte.
3. **Belegte Daten:** Bestehende IDs verwenden und Beziehungen aus tatsächlichen Feldern
   ableiten. Keine neue Kundenzuordnung oder Testanlage allein zur Positivprobe.
4. **Ergebnis:** Quellen-IDs, Verfügbarkeit, Pagination, Trunkierung und unbekannte Werte
   mitführen. Nicht mehr Vollständigkeit behaupten, als der Abruf belegt.
5. **Schreiben:** Falls nötig, konkrete Operation separat freigeben; Vorschau/Review/Digest/
   TTL/Pending/Rückprüfung weiter verwenden. Allgemeine Entwicklungsautonomie reicht nicht.

## Gebündelte Betreiberprüfung für FAQ/Anhänge

Nur erforderlich, wenn der konkrete Ablauf diese deaktivierten Zugriffe benötigt.
Die Datei [check-legacy-read-side-effects.sql](../scripts/check-legacy-read-side-effects.sql)
liefert vier aggregierte Zahlen ohne Artikeltexte oder Zugangsdaten:

```sh
# Auf dem KIX-Host; SQL-Datei dort unter dem angegebenen Pfad bereitstellen.
# Zuvor KIX_DB_CONTAINER auf den eigenen Datenbank-Container setzen.
sudo docker exec -i "$KIX_DB_CONTAINER" sh -c '
  PGPASSWORD="$POSTGRES_PASSWORD" exec psql \
    -X -v ON_ERROR_STOP=1 -P pager=off \
    -U "$POSTGRES_USER" -d "$POSTGRES_DB"
' < check-legacy-read-side-effects.sql
```

Alle Abfragen laufen in `BEGIN READ ONLY` mit `ROLLBACK`. Die Auswertung ist eine
Momentaufnahme. Ein Nullwert bei Risikokandidaten beweist keine zukünftige Schreibfreiheit
und aktiviert keinen Schalter. FAQ-/Anhangsaktivierung und konkrete Live-Proben bleiben
separate Entscheidungen; keine automatischen UPDATEs oder Migrationsaufrufe.

Der alte KIX-Autostart ist vom Nutzer zurückgestellt. Vor einer Live-Abnahme nach Neustart
muss deshalb die tatsächlich angesprochene Instanz bestätigt werden; keine automatische
Änderung der Infrastruktur aus diesem Entwicklungsauftrag.
