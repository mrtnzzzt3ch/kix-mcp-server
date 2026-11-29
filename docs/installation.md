# Installation

**KIX schon per Claude-JSON eingerichtet?** Zuerst [den alten Eintrag sichern und
gezielt deaktivieren](claude-migration.md). **Du möchtest schreiben?** Direkt zur
[Writer-Paket](writer-package.md); das Recherchepaket enthält keine Schreibtools.

## Claude Desktop auf macOS

Zwei Pakete: **KIX Recherche** zum Lesen (diese Anleitung) und
**[KIX Änderungen](writer-package.md)** zum kontrollierten Schreiben. Beide sind getrennt
konfiguriert und bieten keine doppelten Toolnamen.

Das Paket **KIX Recherche** installiert einen lokalen STDIO-Server. Du brauchst eine aktuelle
Claude-Desktop-Version mit UV-Erweiterungen. Die lokal untersuchte Version **7.37095.0**
unterstützt diesen Pakettyp; eine minimale unterstützte Versionsnummer ist nicht nachgewiesen.

### Vorbereiten

- HTTPS-Adresse deiner KIX-API, etwa `https://kix.example.invalid/api/v1`.
- Ein eigenes Agent-Lesekonto mit den für deine Aufgaben nötigen Ressourcen- und Basisrechten.
- DNS-/Netzwerkzugriff vom Mac aus und ein zur Adresse passendes, vertrauenswürdiges Zertifikat.
- Internetzugriff für die erste Einrichtung von verwaltetem Python und Python-Abhängigkeiten.

Kein Administratorkonto eintragen. Ein Paket kann fehlende KIX-Rechte nicht herbeizaubern.

### Paket installieren

1. Die [Downloadseite für v0.28.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases) öffnen.
2. Unter **Assets** die Datei `kix-mcp-server-0.28.0.mcpb` herunterladen; daneben liegt die
   SHA-256-Prüfsumme. Alternativ das Artefakt `kix-desktop-macos` eines erfolgreichen
   Tag-CI-Laufs laden und das Artefakt-ZIP entpacken (dafür ist eine GitHub-Anmeldung nötig).
3. In Claude **Einstellungen → Desktop-App → Erweiterungen verwalten** öffnen.
   Unter **Erweiterte Einstellungen / Extension Developer → Install Extension** die
   `.mcpb`-Datei auswählen. In älteren Versionen beginnt der Weg bei **Erweiterungen**.
4. Die angeforderten Felder ausfüllen:

| Feld | Beispiel / Bedeutung |
| --- | --- |
| Kennung dieser Verbindung | `labor`; kleine Buchstaben, Ziffern, `_` und `-`, höchstens 64 Zeichen |
| KIX API-Adresse | `https://kix.example.invalid/api/v1` |
| KIX-Lesekonto | Der Agent-Login, keine E-Mail-Adresse, sofern diese nicht zugleich Login ist |
| Passwort | Ausschließlich im dafür vorgesehenen sensiblen Feld eingeben |

Die Kennung dient der Orientierung und ist kein Sicherheitsschlüssel. Keine vertraulichen
Kundennamen hineinschreiben. Claude verwaltet die sensible Konfiguration; der Server erfasst
sie beim Prozessstart, entfernt seine `KIX_DESKTOP_`-Variablen aus der Prozessumgebung und
hält die Leserwerte im Speicher. Er legt dafür keine zusätzliche Passwortdatei an.
Die Übergabe vom Host an den Kindprozess bleibt eine Vertrauensgrenze, keine lokale Sandbox.

5. Die Runtime-Einrichtung abwarten, die Erweiterung aktivieren und einen neuen Chat öffnen.
6. [Den kurzen Live-Pilot](desktop-live-pilot.md) durchführen. Nach Konfigurationsänderungen
   die Erweiterung bzw. Claude neu starten; diese Desktop-Verbindung ist pro Prozess gebunden.

### Was dieses Paket lädt

25 Tools für Diagnose, Tickets/Zeitleiste, Assets, Kontakte, Organisationen, Ticket–Asset-Links
und FAQ-Kategorien. Es liest keine bestehende `.env`/`reader.env` und erbt keine Writer-,
Seed-, FAQ-Artikel- oder Anhangsaktivierung. Die entsprechenden Operationen bleiben gesperrt.
Asset-Schema/Attributtools sind sichtbar, aber ohne gezieltes Klassen-/Feldprofil lokal
blockiert. Kontakt-E-Mail-Adressen sind ausgeblendet. Für diese erweiterten Leserprofile
weiter die [privaten Dateikontexte](customer-contexts.md) einsetzen.

### Häufige Stolpersteine

| Beobachtung | Nächster sinnvoller Schritt |
| --- | --- |
| Erweiterung fehlt oder UV-Paket wird abgelehnt | Claude-Version und lokale Erweiterungsrichtlinie prüfen; alternativ Quellcode-Weg verwenden |
| Einrichtung lädt lange | Internetzugang für Python/PyPI prüfen; das Paket enthält keine komplette Offline-Runtime |
| `server_info` meldet `ready` | Der lokale Server antwortet. Erst `kix_check_connection` untersucht die Verbindung |
| Verbindung scheitert | DNS, TLS, Routing und Reverse-Proxy vom Mac prüfen; Zertifikatsprüfung eingeschaltet lassen |
| HTTP 403 | Proxy-Regeln und KIX-Rechte getrennt prüfen; 403 allein beweist keinen Rollenfehler |
| Liste ist leer | Kann leerer Datenbestand oder eingeschränkte Sicht sein; keine Rechte automatisch erweitern |
| Alte und neue KIX-Tools erscheinen doppelt | [Umstiegsanleitung](claude-migration.md) nutzen und die bisherige Verbindung für den Pakettest gezielt deaktivieren |

Für den Pakettest den alten Eintrag zunächst privat sichern und gezielt aus der aktiven
JSON-Konfiguration entfernen. Repository und Konfigurationsdateien bleiben als Rückweg erhalten.

### Updates und Entfernen

Neue Pakete manuell über denselben Installationsweg einspielen; private Pakete aus diesem
Repository besitzen keinen automatisch geprüften Updatekanal. Danach Version mit `server_info`
kontrollieren. Zum Entfernen die Erweiterung in Claude deinstallieren. Ob Claude gespeicherte
Konfiguration dabei vollständig entfernt, ist hier nicht unabhängig geprüft; bei Bedarf auch
Claudes eigene Konfigurationsverwaltung kontrollieren. Es gibt keine vom Server angelegte
Desktop-`reader.env` oder Geschäfts-Schreibjournale dieses Rechercheprofils.

## Aus dem Quellcode

Dieser Weg bleibt für andere MCP-Clients, gezielte Profile und kontrollierte Schreibabläufe.

```sh
uv python install 3.13
uv sync --locked --no-dev
uv run --frozen --no-dev kix-mcp-server
```

Der letzte Befehl startet den STDIO-Server; ohne MCP-Client wartet er. Für Clientkonfiguration,
`.env`, Rechte und alle Toolargumente: [technische Referenz](reference-026.md#installation).
Für getrennte Kundenprofile: [Recherchekontexte](customer-contexts.md). Passwörter gehören
in private lokale Konfiguration, nicht in Startargumente, Git oder Chat.

## Paket selbst bauen

Aus einem geprüften Checkout mit Python3.13/uv:

```sh
uv sync --locked
uv build
uv run --frozen python scripts/build_desktop_bundle.py
uv run --frozen python scripts/check_desktop_bundle.py
```

Der Build bindet die Registry-Versionen aus `uv.lock` und erzeugt daraus einen eigenen
Runtime-Lock. Er benötigt normalerweise Netzwerk für Registry-Metadaten; bei vollständig
gefülltem Cache ist `scripts/build_desktop_bundle.py --offline` möglich. Die Prüfung lädt das offizielle, commit- und
SHA-256-gepinnte MCPB-Schema, installiert nur das gesperrte Paketprojekt und prüft echte
STDIO-Discovery sowie `server_info`. Sie ruft KIX nicht auf und installiert nicht in Claude.
Ergebnis: `dist/kix-mcp-server-0.28.0.mcpb` und `dist/kix-mcp-writer-0.28.0.mcpb` samt Prüfsummen.
Der Writer-Check startet zusätzlich den installierten Helfer in einem echten Terminal-Pseudogerät
und erzeugt ausschließlich ein synthetisches, vollständig deaktiviertes Betreiberprofil. Das Paket enthält das Core-Wheel,
Launcher, Manifest und Runtime-Lock, keinen Beispieladapter und keine lokale Konfiguration.

## Quellen und Nachweisgrenze

[MCPB-Schema0.4](https://github.com/modelcontextprotocol/mcpb/blob/70fe3b34cd6dff1b3bba046638edc72a6467a4fb/src/schemas/0.4.ts),
[UV-Beispiel](https://github.com/modelcontextprotocol/mcpb/blob/70fe3b34cd6dff1b3bba046638edc72a6467a4fb/examples/hello-world-uv/manifest.json),
[Claude-Anleitung für lokale MCP-Server](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop).
Paket-/Schema-/STDIO-Prüfungen und tatsächlich durchgeführte GUI-/KIX-Tests werden im
[Integrationsnachweis](integration-validation.md) getrennt geführt. Dies ist kein Remote-
Custom-Connector; dafür wären ein erreichbarer HTTP-Server und eigene Authentifizierung nötig.
