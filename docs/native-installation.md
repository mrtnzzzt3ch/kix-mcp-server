# Ohne Desktop-Paket einrichten: Linux und andere Clients

Für Linux, Codex und jeden Client, der lokale MCP-Server startet. Auf dem Mac mit Claude Desktop ist das
[Paket](installation.md) einfacher.

Vorher: [KIX vorbereiten](kix-account-setup.md). Du brauchst Git und
[uv](https://docs.astral.sh/uv/getting-started/installation/). Root-Rechte sind nicht nötig.

## 1. Programm installieren

```sh
git clone https://github.com/mrtnzzzt3ch/kix-mcp-server.git "$HOME/apps/kix-mcp-server"
cd "$HOME/apps/kix-mcp-server"
git checkout v0.41.0
uv python install 3.13
uv sync --locked --no-dev
```

`v0.41.0` durch die [neueste Version](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/latest)
ersetzen.

## 2. Zugangsdaten ablegen

Ordner anlegen:

```sh
mkdir -p "$HOME/.config/kix-mcp-server" && chmod 700 "$HOME/.config/kix-mcp-server"
```

Mit einem Editor darin die Datei `.env` anlegen:

```dotenv
KIX_BASE_URL=https://kix.example.invalid/api/v1
KIX_USERNAME=example-reader
KIX_PASSWORD='dein-passwort'
```

Datei schützen:

```sh
chmod 600 "$HOME/.config/kix-mcp-server/.env"
```

Das Passwort nie in Chat, Befehlszeile oder Git. Alle weiteren Schalter stehen kommentiert in
[.env.example](../.env.example).

## 3. Startskript

`~/.config/kix-mcp-server/start-kix.sh`:

```sh
#!/bin/sh
cd "$HOME/.config/kix-mcp-server" || exit 1
exec "$HOME/apps/kix-mcp-server/.venv/bin/kix-mcp-server"
```

```sh
chmod 700 "$HOME/.config/kix-mcp-server/start-kix.sh"
```

Der Ordnerwechsel ist wichtig: `.env` und alle Vorschläge gehören zum Arbeitsordner.

## 4. Prüfen

```sh
cd "$HOME/.config/kix-mcp-server"
```

```sh
"$HOME/apps/kix-mcp-server/.venv/bin/kix-cmdb" check-setup --live
```

| Ergebnis | Bedeutung |
| --- | --- |
| `read_ready` | Tickets und Assets sind lesbar |
| `local_ready` | nur der lokale Start wurde geprüft (ohne `--live`) |
| `possible_http_gateway_denial` | ein Proxy vor KIX blockiert vermutlich; prüfe dort die erlaubten Quelladressen |
| etwas anderes | [Verbindung prüfen](connection-diagnostics.md) |

## 5. Client verbinden

Clients mit `mcpServers`-Konfiguration, eigenen Pfad eintragen:

```json
{"mcpServers":{"kix":{"command":"/home/USER/.config/kix-mcp-server/start-kix.sh"}}}
```

Codex:

```sh
codex mcp add kix -- "$HOME/.config/kix-mcp-server/start-kix.sh"
```

Client neu starten und fragen: „Prüfe die Verbindung zu KIX.“ Startest du das Skript selbst im Terminal,
wartet es still auf einen Client. Das ist kein Fehler.

## Mehr oder weniger Werkzeuge

Standardmäßig sind 48 Werkzeuge da. Asset-Beziehungen, das Schreiben von Verknüpfungen und das Ändern von
Ticketfeldern musst du [über die Modulauswahl](modules.md) dazunehmen.

## Schreiben ohne Desktop-Paket

Lies zuerst [Schreiben einrichten](write-setup.md); die IDs und Regeln sind dieselben. Statt des Dialogs
gibt es die Datei `~/.config/kix-mcp-server/.env.write`, ebenfalls mit `chmod 600`:

```dotenv
KIX_WRITE_ENABLED=true
KIX_WRITE_BASE_URL=https://kix.example.invalid/api/v1
KIX_WRITE_USERNAME=example-writer
KIX_WRITE_PASSWORD='dein-passwort'

# Für alle Ticketfunktionen; damit ist das Anlegen von Tickets schon möglich
KIX_WRITE_NOTE_CHANNEL_ID=1
KIX_WRITE_AGENT_SENDER_TYPE_ID=1
KIX_WRITE_ALLOWED_QUEUE_IDS=[1]
KIX_WRITE_ALLOWED_STATE_IDS=[1,2]
KIX_WRITE_ALLOWED_PRIORITY_IDS=[3]
KIX_WRITE_ALLOWED_TYPE_IDS=[1]
```

Je Funktion kommt hinzu:

| Funktion | Einträge |
| --- | --- |
| Notizen | `KIX_WRITE_NOTES_ENABLED=true` |
| Status | `KIX_WRITE_STATE_CHANGE_ENABLED=true`, `KIX_WRITE_ALLOWED_TARGET_STATE_IDS=[4]` |
| Ticketfelder | `KIX_WRITE_TICKET_FIELDS_ENABLED=true` und mindestens eine Liste `KIX_WRITE_ALLOWED_TARGET_QUEUE_IDS`, `…_PRIORITY_IDS`, `…_TYPE_IDS`, `…_OWNER_IDS`, `…_RESPONSIBLE_IDS`; Modul `ticket_fields` |
| Assets | `KIX_WRITE_ASSET_CREATE_ENABLED=true` und/oder `KIX_WRITE_ASSET_UPDATE_ENABLED=true`, `KIX_WRITE_ASSET_FIELDS={"4":["SectionGeneral.Vendor"]}`, `KIX_WRITE_ASSET_DEPLOYMENT_STATE_IDS=[16]`, `KIX_WRITE_ASSET_INCIDENT_STATE_IDS=[1]` |
| Auswahlwerte, Kontakte, Verweise | `KIX_WRITE_ASSET_CHOICE_FIELDS`, `KIX_WRITE_ASSET_CONTACT_FIELDS`, `KIX_WRITE_ASSET_REFERENCE_FIELDS` mit [denselben JSON-Werten](asset-writes.md#auswahlwerte-kontakte-und-verweise) wie im Dialog |
| Verknüpfungen | `KIX_WRITE_LINKS_ENABLED=true`, `KIX_WRITE_LINK_TYPES={"ConfigItem-ConfigItem":["DependsOn"]}`; Modul `link_writes` |

`kix_writer_info` und den Helfer **KIX Freigabe** gibt es hier nicht.

### Freigeben

Du gibst im Terminal frei, nicht im Chat. Plan-ID und SHA-256 stehen in der Vorschau. Zuerst in den
Arbeitsordner:

```sh
cd "$HOME/.config/kix-mcp-server"
```

Vollständig ansehen:

```sh
"$HOME/apps/kix-mcp-server/.venv/bin/kix-write" show --plan-id PLAN_ID
```

Bei Asset-Änderungen zeigt der Befehl nur die geänderten Felder; alles andere bleibt erhalten.

Freigeben. **Der Befehl selbst ist die Freigabe**, es folgt keine Rückfrage:

```sh
"$HOME/apps/kix-mcp-server/.venv/bin/kix-write" approve --plan-id PLAN_ID --sha256 SHA256
```

| Vorschlag für | Programm |
| --- | --- |
| Tickets, Notizen, Status, Ticketfelder | `kix-write` |
| Assets | `kix-asset-write` |
| Verknüpfungen | `kix-link-write` |

Auch hier gelten 15 Minuten ab der Vorbereitung und die Regeln für
[unklare Ergebnisse](approval.md#wenn-das-ergebnis-unklar-ist). Ein Abschluss ungeklärter Vorgänge ist
ohne Desktop-Paket nicht möglich.

## Aktualisieren

Client beenden, dann mit der neuen Versionsnummer:

```sh
cd "$HOME/apps/kix-mcp-server"
```

```sh
git fetch --tags && git checkout vX.Y.Z && uv sync --locked --no-dev
```

Deine Einstellungen und Vorschläge in `~/.config/kix-mcp-server` bleiben, wo sie sind.

## Was erprobt ist

Installation, Lesen und eine freigegebene Ticketanlage unter Ubuntu 24.04 mit Version 0.37.0, Schreiben von
Verknüpfungen und Kontakten unter Linux mit späteren Versionen. Codex wurde lesend mit 0.30.0 geprüft. Der
Alltag mit einem grafischen MCP-Client unter Linux ist noch nicht geprüft.
