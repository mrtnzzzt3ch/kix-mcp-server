# Getrennte Verbindungen für mehrere Kunden

Für Installationen [ohne Desktop-Paket](native-installation.md), wenn du mehrere KIX-Systeme oder Konten
sauber getrennt **lesen** willst. Jede Verbindung bekommt einen eigenen Ordner und einen eigenen Eintrag im
Client. Schreiben ist in diesem Modus gesperrt.

## Einrichten

Je Kunde ein Ordner. Der Name darf Kleinbuchstaben, Ziffern, `-` und `_` enthalten:

```sh
mkdir -p "$HOME/.config/kix-contexts/kunde-a" && chmod 700 "$HOME/.config/kix-contexts/kunde-a"
```

Darin die Datei `reader.env` anlegen:

```dotenv
KIX_BASE_URL=https://kix-kunde-a.example.invalid/api/v1
KIX_USERNAME=kunde-a-reader
KIX_PASSWORD='dein-passwort'
```

```sh
chmod 600 "$HOME/.config/kix-contexts/kunde-a/reader.env"
```

Im Client je Kunde ein Eintrag mit eigenen Pfaden:

```json
{
  "mcpServers": {
    "kix-kunde-a": {
      "command": "/home/USER/apps/kix-mcp-server/.venv/bin/kix-mcp-server",
      "env": {"KIX_MCP_CONTEXT_DIR": "/home/USER/.config/kix-contexts/kunde-a"}
    }
  }
}
```

Client neu starten und „Ruf server_info auf“ fragen: Unter `context` steht der Ordnername.

## Gut zu wissen

- Gelesen wird nur diese eine Datei, keine andere `.env`. Fehlt etwas, bricht der Server ab, statt
  ein anderes Konto zu nehmen.
- Weitere erlaubte Einträge: `KIX_TIMEOUT`, `KIX_CONTACT_EMAIL_ENABLED` und die Lesefreigaben
  `KIX_ASSET_…` aus [.env.example](../.env.example).
- Der Pfad muss vollständig sein und darf keine symbolischen Links enthalten.
- FAQ-Artikel und Anhänge bleiben gesperrt.
- Gleiche IDs bei zwei Kunden meinen verschiedene Objekte.

**Das trennt deine Konfiguration, nicht die Rechte in KIX.** Darf ein Konto zu viel sehen, sieht Claude es
auch. Prüfe die Rollen in jedem System. Ein Suchfilter nach Organisation ist keine Zugriffsgrenze.
