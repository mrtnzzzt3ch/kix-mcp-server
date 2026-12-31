# Installation in Claude Desktop (macOS)

Dauert wenige Minuten. Ohne Git, ohne Terminal, ohne JSON-Datei.

**Vorher:** [Lesekonto in KIX anlegen](kix-account-setup.md). Du benutzt Linux oder einen anderen
MCP-Client? Dann [hier entlang](native-installation.md).

## Das brauchst du

- Claude Desktop auf einem Mac, dazu Internet beim ersten Start (Python wird automatisch geladen)
- Login und Passwort des Lesekontos
- die **API-Adresse** deines KIX

**API-Adresse finden:** Sie beginnt mit `https://` und endet mit `/api/v1`. Das ist oft **nicht** die
Adresse, unter der du KIX im Browser öffnest, denn Oberfläche und API können auf verschiedenen Namen
oder Ports laufen. Frag im Zweifel die Person, die KIX betreibt. Das Zertifikat muss gültig sein;
`http://` wird abgelehnt.

## Installieren

1. Von der [Downloadseite](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/latest) die Datei
   mit der Endung **`.mcpb`** laden.
2. In Claude Desktop **Einstellungen → Desktop-App → Erweiterungen** öffnen und die Datei
   hineinziehen. Alternativ: **Erweiterte Einstellungen → Erweiterung installieren**. Die Namen der
   Menüs können je nach Claude-Version abweichen.
3. Vier Felder ausfüllen:

| Feld | Eintragen |
| --- | --- |
| Kurzname der Leseverbindung | `desktop` stehen lassen |
| KIX-API-Adresse | z. B. `https://kix.example.invalid/api/v1` |
| KIX-Lesekonto | z. B. `example-reader` |
| Passwort des Lesekontos | nur hier eingeben, nie im Chat |

   Das erste Feld heißt bis Version 0.41.0 noch „Kennung dieser Verbindung“.

4. **Alle übrigen Felder unverändert lassen.** Der Dialog zeigt sie immer an. Für reines Lesen
   brauchst du sie nicht.
5. Speichern, Claude mit **⌘Q** beenden und neu öffnen.

## Prüfen

In einem neuen Chat:

```text
Ruf server_info auf und danach kix_check_connection.
```

- `server_info` meldet die installierte Version und `ready`. Das prüft nur dein Programm, nicht KIX.
- `kix_check_connection` meldet sich an KIX an und probiert fünf Bereiche. `endpoint_ok` überall ist
  das beste Ergebnis. Hast du einen Bereich absichtlich nicht freigegeben, ist `forbidden` dort richtig.

Klappt etwas nicht: [Verbindung prüfen](connection-diagnostics.md).

**Weiter:** [Erste Schritte](getting-started.md)

## Aktualisieren und entfernen

**Neue Version:** die neue `.mcpb`-Datei genauso installieren, danach ⌘Q und neu öffnen. Einstellungen,
Vorschläge und Freigaben bleiben erhalten.

**Entfernen:** in Claude unter Erweiterungen. Die private Ablage
`~/Library/Application Support/kix-mcp-server/` bleibt dabei liegen. Lösche sie nicht, solange ein
[Schreibvorgang ungeklärt](approval.md#ungeklärten-vorgang-abschließen) ist.

**Schon ein KIX-Eintrag in `claude_desktop_config.json`?** Dann laufen zwei gleichnamige Server.
Claude beenden, die Datei sichern und nur den alten KIX-Eintrag unter `mcpServers` entfernen.

## Gut zu wissen

- Passwörter gehen aus dem Dialog an das lokale Programm. Sie können in den erweiterten Details der
  Erweiterung lesbar sein. Davon keine Screenshots teilen.
- Das Paket öffnet keinen Port und braucht keinen Zusatzdienst. Windows wird nicht unterstützt.
