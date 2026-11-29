# Writer-Paket und lokale Freigabe – Entwurf für 0.28

**Status:** Architekturentwurf, noch keine implementierte Writer-Erweiterung.
**Auftrag:** Nach dem bestandenen Recherchepilot eine verständliche Paket-Einrichtung
für die vorhandenen Schreibfunktionen ausarbeiten. Neue Geschäftsoperationen, reale
Schreibtests, Rechteänderungen und automatische Migration sind nicht Teil dieses Entwurfs.

## 1. Produktentscheidung

Zwei lokale Erweiterungen aus demselben kleinen Python-Kern:

| Erweiterung | Aufgabe | Angebotene Tools |
| --- | --- | --- |
| KIX Recherche | Daten nachschlagen | Bestehende 25 Tools unverändert |
| KIX Änderungen | Geprüfte Änderungen vorbereiten/ausführen | Zehn bestehende Prepare-/Execute-Tools und eine eigene lokale Diagnose `kix_writer_info` |

Der Writer bietet keine gleichnamigen Recherchetools und kein zweites `server_info` an.
Die interne erneute Ziel-/Metadatenprüfung bleibt Teil der Schreiboperation. Es gibt keine
automatische Übergabe eines im Recherchepaket gefundenen Objekts an den Writer: Ziel-URL,
Konto, IDs und Snapshot werden im Schreibkontext eigenständig gebunden. Gleiche IDs in
zwei Systemen bedeuten keine gleiche Identität.

**Alternativen:** Ein einziges Paket mit Schreibschalter wäre im Dialog kürzer, würde aber
Rechercherechte und Writer-Zugang/Freigabeablage vermischen. Eine vollständig eigene native
Freigabe-App bietet mehr Komfort, verlangt jedoch eine zusätzliche Plattform-/Signierungs-
und Updatekette. Empfehlung für 0.28: getrenntes Writer-Paket und kleiner lokaler Prüfer,
der per Doppelklick ein Terminalfenster öffnet. Kein Checkout, kein globales uv/Python und
keine manuell zusammengesetzte Freigabezeile im normalen Ablauf. Das ist ausdrücklich noch
keine vollständige grafische Freigabeanwendung.

## 2. Einrichtung ohne JSON-Handarbeit

Der MCPB-Dialog erhält drei Felder:

- Technische Kontextkennung, entsprechend den bisherigen Zeichen-/Längengrenzen.
- Passwort des separaten Schreibkontos als sensibles Hostfeld.
- Optional eine bestehende Betreiber-Profildatei über den Dateidialog.

Ohne ausgewählte Datei gilt genau der private Standardpfad des Kontexts. Fehlt dort das
Profil, startet nur die lokale Einrichtung; alle KIX-Schreibwerkzeuge scheitern vor Auth
mit einer konkreten Einrichtungsanweisung. Eine ausdrücklich gewählte, fehlerhafte Datei
führt niemals zum Rückfall auf den Standard. Keine `.env.write`-/Umgebungs-/Seed-Fallbacks.

Ein lokal erzeugter, fester Helfer **KIX Freigabe.command** bietet:

1. **Einrichtung:** HTTPS-API-Adresse und Writer-Login eingeben, benötigte Operationen wählen
   und geprüfte ID-/Klassen-/Feldprofile erfassen. Noch keine KIX-Anmeldung oder Schreibprobe.
2. **Profilprüfung:** Ziel, Funktionen und offene/ungültige Angaben verständlich zusammenfassen.
   Bestehende Profile nur nach ausdrücklicher lokaler Bestätigung ersetzen.
3. **Vorschläge prüfen:** Einen privaten gespeicherten Vorschlag auswählen und vollständig
   anzeigen; danach optional genau diesen Vorschlag freigeben.

Das Passwort wird niemals in das Profil oder den Helfer geschrieben. Der MCPB-Host verwaltet
es und übergibt es an den Writer-Prozess. Sensible Hostfelder sind keine Garantie gegen
Klartextanzeige in erweiterten Hostdetails; dies wurde beim Recherchepilot beobachtet.

Die Profilpflege ist eine Betreiberaufgabe: Der Server erfindet weder IDs noch Rollen und
verleiht keine KIX-Rechte. Nicht unterstützte Klassenstrukturen müssen verständlich blockieren.
0.28 führt keine neuen API-Endpunkte für automatische ID-/Rollenermittlung ein.

## 3. Profildatei und Prozessbindung

Versionierter, strikter JSON-Vertrag `WorkbenchProfile` mit:

- `schema_version=1`, `context_id`, `base_url`, `writer_login`.
- Expliziter Liste erlaubter Operationen: create_ticket, add_note, set_state,
  create_asset, update_asset. Standard leer, keine impliziten Freigaben.
- Ticket-Zuordnungslisten, geprüften Notizkanal-/Absendertyp-IDs, Zielstatuslisten.
- Asset-Klassen-/Feldprofilen sowie Einsatz-/Vorfallsstatuslisten.

Unbekannte Felder, Duplikatschlüssel, zu große Dateien und ungültige aktive Profile
blockieren vor Auth. Vorhandene Grenzen/Validatoren wiederverwenden. Inaktive Bereiche
benötigen keine erfundenen Platzhalter. Für aktive Ticketoperationen bleiben die heutigen
vollständigen Zuordnungslisten erforderlich, auch wenn zunächst nur Notizen gebraucht werden.

Ziel und Konto werden beim ersten erfolgreichen Profilgebrauch an den Prozess gebunden.
Ein Ziel-/Kontowechsel erfordert Neustart. Lokale Policy-Änderungen werden erneut validiert;
ihr kanonischer SHA-256 ändert die Vorschlagsbindung. Ein alter Plan darf damit keine neue
Policy übernehmen. Das Passwort wird beim Prozessstart erfasst und aus dessen Umgebung
entfernt; Validierung erst bei einem KIX-Tool-Aufruf, keine Auth beim Start/Diagnose/Setup.

Eine eigene versiegelte Workbench-Konfigurationsquelle ergänzt die vorhandene Recherche-
quelle. Der ResearchContext wird nicht schreibfähig gemacht. Writer-Start mit widersprüchlichem
Recherchekontext scheitert kontrolliert. Nur KIX_WRITE_-Modelle bekommen die passende Quelle;
Seed, FAQ, Attachments und allgemeine Leserquellen werden nicht als Ausweichwege aktiviert.

## 4. Private Ablage und bestehende Sperren

macOS-Standard: `~/Library/Application Support/kix-mcp-server/workbench/`.
Unterverzeichnisse: profiles/, writes/, writes/assets/ und launcher/. Eine private
workspace.json enthält nur eine einmal erzeugte workspace_id, keine Zugangsdaten.
Verzeichnisse 0700, Dateien 0600, Helfer 0700; Besitzer-/Symlink-/Größenprüfungen wie bisher.

Die Schreibablage ist gemeinsam für lokale Writer-Kontexte desselben Unix-Nutzers. Bestehende
API-/Zielschlüssel sperren damit auch über Profile und Prozesse hinweg; kein eigenes
Pending-Verzeichnis je Paketversion oder Kontext. Keine verteilte Sperrgarantie.

Neue Resolver `ticket_directory()` und `asset_directory()` ersetzen direkte DIRECTORY-
Zugriffe in service, notes, states, state_guard, asset_store und asset_ops. Ohne Workbench
bleiben heutige CWD-Pfade und die vorhandenen CLI-Verträge unverändert. Keine pauschale
chdir-Lösung, kein Umdefinieren des Recherchekontexts und keine Daten im Erweiterungsverzeichnis.

Jeder neue Desktop-Vorschlag enthält eine optionale, in seinen Digest eingeschlossene
`local_binding` (workspace_id, context_id, profile_sha256). Bei alten Plänen fehlt sie in der
Serialisierung vollständig; bekannte historische Digests dürfen sich nicht ändern. Desktop-
Ausführung verlangt passende Bindung, alte ungebundene Pläne werden nicht übernommen.
Legacy-Ausführung darf gebundene Pläne nicht ohne passenden Workbench-Kontext ausführen.

**Migration:** Alte Journale/Freigaben werden weder kopiert noch gelöscht. Vor Umstieg aktive
alte Writer beenden und unklare Ausgänge im bisherigen Verzeichnis klären. Der neue Server
kann unbekannte Ablagen anderer Installationen nicht entdecken; das ist eine ausdrückliche
Betreibergrenze. Neue Ablage ist kein Wiederholungsnachweis und kein Mittel, Pending zu umgehen.

## 5. Unabhängige Freigabe

Der Helfer verwendet den Python-Interpreter der installierten Erweiterung und einen festen,
korrekt gequoteten Programmeinstieg. Keine Secrets in Startargumenten. Stabile private
Helferposition; nach Paketupdate wird nur der Runtime-Verweis atomar aktualisiert. Vorschläge,
Quittungen und Pending bleiben liegen. Nach Deinstallation/Runtimeverlust scheitert der
Helfer kontrolliert; eine beliebige neue Runtime wird nicht automatisch aus dem Netz geladen.

Der Prüfer arbeitet vollständig offline und verlangt ein interaktives Terminal. Er zeigt
Ziel/Konto/Operation, Ablaufzeit, Snapshot/Änderungen und die vollständige gespeicherte Payload.
Keine still gekürzten Pflichtangaben. KIX-Inhalte werden als Daten angezeigt; Steuerzeichen
werden escaped, keine Shell-/HTML-Ausführung. Nach ausdrücklicher Bestätigung genehmigt er
nur Plan-ID plus tatsächlich gelesenen Digest. Abbruch oder EOF erzeugen keine Freigabe.

Kein Genehmigungswerkzeug über MCP, kein lokaler HTTP-Freigabeendpunkt und kein automatisches
Öffnen/Bestätigen durch Prepare. Der normale Ablauf: Claude bereitet vor → Nutzer startet
Helfer → Nutzer prüft/genehmigt → Claude führt denselben gebundenen Plan aus.

Beliebige Shell-/Datei-/UI-Rechte desselben Unix-Nutzers bleiben eine separate Vertrauensgrenze.
Ein interaktives Terminal beweist nicht die menschliche Identität. Kein Schutzversprechen
gegen einen Agenten, dem zusätzlich umfassende Rechnersteuerung eingeräumt wurde.

## 6. Erhaltene Geschäftsgrenzen

Alle bestehenden Ziel-/Snapshot-/Schema-/Konto-Prüfungen, 15-Minuten-TTL, frische Prüfung
nach Netzvorbereitung, persistentes Pending vor Request und strenge Rückprüfung bleiben.
Keine neuen Geschäftsmethoden, keine automatischen Wiederholungen, kein Bereinigen unklarer
Ergebnisse, keine atomare KIX- oder globale Nebenwirkungsfreiheit. Neue Live-Schreiboperationen
benötigen weiter eine eigene konkrete Freigabe; der Entwicklungsauftrag ersetzt sie nicht.

Das Recherchepaket0.27.1 bleibt als bestehendes Release unverändert. Neuer Writer bekommt
eigenen Paketnamen und Helfer; kein nachträgliches Öffnen des alten Pakets über Umgebungsflags.

## 7. Abnahme und Reihenfolge

1. Gemeinsame private Ablage und optionale Planbindung, vollständig rückwärtskompatibel.
2. Isolierte Workbench-Quelle und striktes Betreiberprofil; Setup offline, kein Kontowechsel.
3. Menschlicher Prüf-/Freigabehelfer, einschließlich Manipulations-/Abbruch-/Ablauftests.
4. Eigenständiger MCPB-Build, echte extrahierte STDIO-Prüfung, parallele Discovery beider Pakete.
5. Anleitung vom Erststart bis Quittung; Aktualisierung/Runtimeverlust/Legacy-Pending erklären.
6. Erst danach gesondert freigegebener, genau begrenzter Live-Schreibpilot.

Nicht Teil von 0.28: allgemeiner Import/Export, weitere Seed-Objektarten, Remote-HTTP,
Kundenadapter, native Freigabe-App oder neue KIX-Schreibfunktionen. Diese Themen können die
Workbench später nutzen, ohne den Server auf konkrete externe Projekte festzulegen.
