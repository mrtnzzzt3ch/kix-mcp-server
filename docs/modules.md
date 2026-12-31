# Nur bestimmte Werkzeuge laden

Für Installationen [ohne Desktop-Paket](native-installation.md). Das Desktop-Paket bringt immer alle 52
Werkzeuge mit.

Weniger Werkzeuge machen es dem Modell leichter, das richtige zu wählen. Die Auswahl steht in der Variablen
`KIX_MCP_MODULES`, zum Beispiel im [Startskript](native-installation.md#3-startskript) vor `exec`:

```sh
export KIX_MCP_MODULES='["connection","tickets","assets"]'
```

**Nicht in `.env` eintragen**, dort wird sie nicht gelesen. Danach den Client neu starten.

| Einstellung | Ergebnis |
| --- | --- |
| nicht gesetzt | alle Module außer den drei unten markierten: 48 Werkzeuge |
| Liste | genau diese Module und `server_info` |
| `[]` | nur `server_info` |

## Module

| Modul | Werkzeuge | Inhalt |
| --- | ---: | --- |
| `connection` | 1 | Verbindung prüfen |
| `tickets` | 5 | auflisten, suchen, Details, Artikel, Kataloge |
| `ticket_history` | 2 | Verlauf und Zeitleiste |
| `ticket_attachments` | 1 | [Anhänge](attachments.md), zusätzlich gesperrt |
| `ticket_create` | 2 | Ticket anlegen |
| `ticket_notes` | 2 | interne Notiz |
| `ticket_states` | 2 | Status ändern |
| `ticket_fields` | 2 | Queue, Priorität, Typ, Zuständige; **nicht im Standard** |
| `assets` | 11 | suchen, Felder, Schema, Kataloge, identifizieren |
| `asset_create` | 3 | Asset prüfen und anlegen |
| `asset_update` | 3 | Asset prüfen und ändern |
| `ticket_asset_links` | 2 | Verknüpfungen Ticket–Asset lesen |
| `asset_links` | 1 | Verknüpfungen Asset–Asset lesen; **nicht im Standard** |
| `link_writes` | 4 | Verknüpfungen anlegen, entfernen; **nicht im Standard** |
| `contacts` | 4 | Kontakte |
| `organisations` | 4 | Organisationen |
| `faq` | 3 | [FAQ-Artikel](faq.md), zusätzlich gesperrt |
| `faq_categories` | 2 | FAQ-Kategorien |

Willst du ein nicht enthaltenes Modul **zusätzlich** zum Standard, musst du alle gewünschten Module
aufzählen.

Ein geladenes Schreibmodul darf noch nichts schreiben, dafür braucht es die
[Schreibkonfiguration](native-installation.md#schreiben-ohne-desktop-paket). Umgekehrt ist die Auswahl kein
Ersatz für Rechte in KIX. Ein Tippfehler im Modulnamen verhindert den Start, statt still alles zu laden.
