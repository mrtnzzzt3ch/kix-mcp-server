# Installation

Ab **0.30.0** ist der normale Weg ein gemeinsames Paket **KIX**: Recherche und optionales
Schreiben, vollständig im vorhandenen Erweiterungsdialog konfiguriert.

Für **Linux und macOS ohne Paketdialog**: [native STDIO-/CLI-Einrichtung](native-installation.md).

## Zuerst KIX vorbereiten

**[Lesekonto, optionales Schreibkonto und Rollenzuordnung einrichten](kix-account-setup.md).**
Die Anleitung beginnt im KIX-Admin-Modul und enthält eine Zuordnungstabelle sowie
begrenzte Recherche-/Notizrollen. Erst danach die Zugangsdaten im MCP-Client eintragen.

## Paket installieren

**[Installation, alle Formularfelder und Umstieg von zwei Paketen](package-dialog.md)**

Keine zusätzliche Weboberfläche und keine Terminal-Einrichtung. Der lokale Helfer bleibt
für konkrete Schreibfreigaben und den begründeten Abschluss offener Notizen zuständig.

Für alte manuelle MCP-Einträge zuerst [gezielt sichern/deaktivieren](claude-migration.md).
Für die erste Recherche nach der Installation: [Desktop-Live-Pilot](desktop-live-pilot.md).

### Voraussetzungen und Grenzen

- Aktuelles Claude Desktop auf macOS mit UV-Erweiterungen; eine minimale unterstützte
  Versionsnummer ist weiterhin nicht nachgewiesen.
- HTTPS-API-Adresse bis /api/v1 und eigener Agent mit Leserechten. Für Schreiben zusätzlich
  separates Konto und geprüfte Policy-/Serverrechte.
- Erreichbares KIX, passende DNS-/TLS-Konfiguration und Internet bei der Runtime-Ersteinrichtung.
- Keine automatische Anmeldung beim Start oder bei lokalen Diagnosen. kix_check_connection
  verwendet den Leser; dessen Erfolg beweist keine Writer-Rechte.

Die 44 angebotenen Tools umfassen Recherche, lokale Diagnose und kontrollierte Schreibwege.
Sichtbarkeit ist keine Aktivierung: Ohne passende Schalter und Konfiguration bleiben Writes
gesperrt. Asset-Schreibfelder erweitern keine Leser-Attribute; Kontakt-E-Mails bleiben
ausgeblendet. Kein automatisches Erben alter dotenv-/Seed-/Writer-Zugänge.

Die getrennten Pakete bis 0.29 sind ein historischer Kompatibilitätsweg; die
[alte Writer-Anleitung](writer-package.md) bleibt dafür erhalten. Neue Einrichtung siehe
[gemeinsamer Paketdialog](package-dialog.md).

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
Normaler Build: `dist/kix-mcp-server-<Version>.mcpb` samt Prüfsumme (z.B. `dist/kix-mcp-server-0.37.0.mcpb`).
Build und Paketprüfung laufen auch unter Linux x86_64 (geprüft 19.12.2026 mit v0.37.0).
Der Check startet zusätzlich einen synthetisch konfigurierten Writer im selben Paket und
prüft den review-only Helfer über ein echtes Terminal-Pseudogerät. Er kontaktiert KIX nicht.
Mit `--kind writer` kann der separate Legacy-Writer weiterhin gezielt gebaut/geprüft werden. Das Paket enthält das Core-Wheel,
Launcher, Manifest und Runtime-Lock, keinen Beispieladapter und keine lokale Konfiguration.

## Quellen und Nachweisgrenze

[MCPB-Schema0.4](https://github.com/modelcontextprotocol/mcpb/blob/70fe3b34cd6dff1b3bba046638edc72a6467a4fb/src/schemas/0.4.ts),
[UV-Beispiel](https://github.com/modelcontextprotocol/mcpb/blob/70fe3b34cd6dff1b3bba046638edc72a6467a4fb/examples/hello-world-uv/manifest.json),
[Claude-Anleitung für lokale MCP-Server](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop).
Paket-/Schema-/STDIO-Prüfungen und tatsächlich durchgeführte GUI-/KIX-Tests werden im
[Integrationsnachweis](integration-validation.md) getrennt geführt. Dies ist kein Remote-
Custom-Connector; dafür wären ein erreichbarer HTTP-Server und eigene Authentifizierung nötig.
