# Schreibfunktionen einrichten

**Kurzfassung:** Schreiben ist bereits implementiert. Das aktuelle Desktop-Paket **KIX
Recherche** bietet dafür aber keinen Einrichtungsdialog und keine Schreibtools. Es gibt
keinen Schalter, der das Paket nachträglich zum Writer macht. Dafür benötigst du derzeit
den Quellcode-/CLI-Weg. Die komfortable Paketinstallation deckt somit noch nicht den
vollständigen Funktionsumfang ab.

## Wähle deinen Weg

| Gewünschte Aufgabe | Einrichtung |
| --- | --- |
| Nur recherchieren | [Desktop-Paket](installation.md) |
| Neue Tickets, interne Notizen, gezielte Statusänderungen | Quellcode-Server + `.env.write` + lokale Freigabe-CLI |
| Assets anlegen oder über neue Versionen ändern | Derselbe Quellcode-Weg + zusätzliche Klassen-/Feld-/Statusprofile |
| Synthetische Testtickets erzeugen | [Eigenes Seed-CLI](seed-generator.md), keine MCP-Schreibtools |

FAQ-, Kontakt-, Organisations- und Link-Schreiboperationen sind damit nicht freigegeben
oder implementiert. Allgemeine Imports/Exports sind [ein separater Entwurf](developer-toolkit.md).

## 1. Server und zwei Zugänge vorbereiten

Im vorhandenen Checkout mit Python3.13 und uv:

```sh
uv sync --locked --no-dev
```

Für Leserfunktionen die private `.env`, für Schreibfunktionen eine **separate** private
`.env.write` im Arbeitsverzeichnis des Servers verwenden. Bereits vorhandene Dateien
beibehalten und lokal prüfen. Das Passwort des minimal berechtigten Schreibkontos gehört
nur in diese lokale Konfiguration; ein Lesekonto wird nicht automatisch zum Schreibkonto.
Ein Dateirecherchekontext (`KIX_MCP_CONTEXT_DIR`) blockiert Geschäftsschreiben vollständig.
Für den Writer darf dieser Prozessschalter deshalb nicht gesetzt sein.

## 2. Genau die benötigten Funktionen konfigurieren

Für einen **neuen Ticket-Writer** ist dies der vollständige Ausgangsblock für `.env.write`.
Bereits bestehende Konfiguration nicht überschreiben. URL/Login/Passwort lokal ersetzen;
die leeren Listen mit den **an der Zielinstanz geprüften IDs** füllen. Danach nur die
gewünschten Schalter aktivieren. Mit leeren Listen bleibt die Einrichtung absichtlich ungültig.

```dotenv
KIX_WRITE_ENABLED=false
KIX_WRITE_BASE_URL=https://kix-test.example.invalid/api/v1
KIX_WRITE_USERNAME=writer
KIX_WRITE_PASSWORD=
KIX_WRITE_TIMEOUT=15
# Platzhalter 0 durch belegte IDs für internen Notizkanal und Agent-Absendertyp ersetzen:
KIX_WRITE_NOTE_CHANNEL_ID=0
KIX_WRITE_AGENT_SENDER_TYPE_ID=0
KIX_WRITE_ALLOWED_QUEUE_IDS=[]
KIX_WRITE_ALLOWED_STATE_IDS=[]
KIX_WRITE_ALLOWED_PRIORITY_IDS=[]
KIX_WRITE_ALLOWED_TYPE_IDS=[]
# Nur bei Bedarf einschalten:
KIX_WRITE_NOTES_ENABLED=false
KIX_WRITE_STATE_CHANGE_ENABLED=false
KIX_WRITE_ALLOWED_TARGET_STATE_IDS=[]
```

Für **Assets** dieselben Writer-Zugangsdaten und den allgemeinen Schalter verwenden;
die Ticket-spezifischen Listen werden für reine Asset-Operationen nicht benötigt. Zusätzlich:

```dotenv
KIX_WRITE_ASSET_CREATE_ENABLED=false
KIX_WRITE_ASSET_UPDATE_ENABLED=false
KIX_WRITE_ASSET_FIELDS={}
KIX_WRITE_ASSET_DEPLOYMENT_STATE_IDS=[]
KIX_WRITE_ASSET_INCIDENT_STATE_IDS=[]
```

`KIX_WRITE_ASSET_FIELDS` ordnet ausdrücklich freigegebene Feldpfade ihren tatsächlichen
Klassen-IDs zu. Kein allgemeines „alle Felder“-Profil. Zuerst eigene Definitionen prüfen;
unterstützte Typen, Pflichtfelder und erhaltene Werte begrenzen mögliche Updates.

Nach dem Befüllen genau die benötigte Funktion aktivieren:


| Funktion | Erforderliche lokale Konfiguration | KIX-Rechte und geprüfte IDs |
| --- | --- | --- |
| Ticketanlage | `KIX_WRITE_ENABLED=true`, Writer-URL/Login/Passwort; Kanal-/Absendertyp sowie Queue-/Status-/Prioritäts-/Typ-Freigabelisten | Ticket-CREATE auf Ressourcen- und Basisebene; ID-Werte an der eigenen Instanz prüfen |
| Interne Notiz | Zusätzlich `KIX_WRITE_NOTES_ENABLED=true`; dieselbe Ticket-Konfiguration | Ziel lesen und Artikel anlegen dürfen; Ticket-CREATE allein beweist das nicht |
| Statuswechsel | Zusätzlich `KIX_WRITE_STATE_CHANGE_ENABLED=true`, `KIX_WRITE_ALLOWED_TARGET_STATE_IDS` | Ticket lesen/ändern und benötigte Statusdefinitionen lesen; nur unterstützte new/open/close-Typen |
| Asset-Anlage | `KIX_WRITE_ENABLED=true`, `KIX_WRITE_ASSET_CREATE_ENABLED=true`, Writer-Zugang und Asset-Profile | Erlaubte Klassen/Felder/Zustände sowie passende Resource-/Base::Asset-Rechte |
| Asset-Änderung | Zusätzlich bzw. separat `KIX_WRITE_ASSET_UPDATE_ENABLED=true` | Ziel lesen und neue Version anlegen dürfen; keine beliebigen Root-Patches |

**Vollständige Konfigurationsblöcke und die jeweiligen Grenzen:**
[Ticketanlage](mcp-ticket-creation.md#getrennte-konfiguration) ·
[Notizen](internal-ticket-notes.md#opt-in-und-rechte) ·
[Statuswechsel](ticket-state-changes.md#separate-aktivierung) ·
[Asset-Anlage/-Änderung](asset-details-and-writes.md#getrennte-lokale-feldfreigaben).

Keine Beispiel-IDs blind übernehmen. Dateien mit `chmod 600 .env .env.write` schützen.
Benachrichtigungen und Automatisierungen der Zielinstanz vor konkreten Schreibtests prüfen.
Ein interner Artikel garantiert keine globale Nebenwirkungsfreiheit.

## 3. Claude über den Quellcode-Server verbinden

Der JSON-Eintrag in `claude_desktop_config.json` sieht beispielsweise so aus. Die beiden
absoluten Pfade ersetzen und den Eintrag unter dem bestehenden `mcpServers` ergänzen;
nicht die gesamte Konfigurationsdatei ersetzen:

```json
{
  "mcpServers": {
    "kix-workbench": {
      "command": "/absoluter/pfad/zu/uv",
      "args": [
        "--directory", "/absoluter/pfad/kix-mcp-server",
        "run", "--frozen", "--no-dev", "kix-mcp-server"
      ],
      "env": {
        "KIX_MCP_MODULES": "[\"tickets\",\"ticket_create\",\"ticket_notes\",\"ticket_states\",\"assets\",\"asset_create\",\"asset_update\"]"
      }
    }
  }
}
```

Dieses Beispiel zeigt die verfügbaren Schreibbereiche; für deinen Einsatz nur die
benötigten Module auswählen. Die Modulauswahl aktiviert keinen Schreibschalter und
verleiht keine KIX-Rechte. `--directory` bestimmt auch den Ort von `.env`, `.env.write`
und lokalen Vorschlägen/Journals. Ein unerwartet geerbtes `KIX_MCP_CONTEXT_DIR` muss vor
Start dieses Prozesses entfernt werden; die Moduleinstellung überschreibt es nicht.

Claude vollständig beenden und neu starten. Für den ersten Writer-Test das Recherchepaket
in Claude deaktivieren, um gleichnamige Tools eindeutig zuzuordnen. Ein Paket-Update migriert
keine bestehende Writer-Konfiguration.

## 4. Vorschau, lokale Freigabe, einzelne Ausführung

Am Beispiel einer Ticketanlage:

1. Claude erstellt mit `kix_prepare_ticket` einen Vorschlag aus deinen tatsächlichen,
   geprüften IDs und Inhalten. Dies ist noch keine Ticketanlage.
2. Im **gleichen Checkout/Arbeitsverzeichnis** selbst prüfen:

   ```sh
   uv run --frozen --no-dev kix-write show --plan-id '<Plan-ID>'
   ```

3. Nur wenn Ziel und Inhalt stimmen und genau diese Operation freigegeben ist:

   ```sh
   uv run --frozen --no-dev kix-write approve --plan-id '<Plan-ID>' --sha256 '<SHA-256 aus der Prüfung>'
   ```

4. Claude darf anschließend `kix_create_ticket` für genau diese Plan-ID und diesen Digest
   aufrufen. Für Notizen/Status gelten die entsprechenden Prepare-/Ausführungswerkzeuge;
   Asset-Vorschläge prüfen und genehmigen über `kix-asset-write show`/`approve`.

Die Freigabe läuft nach 15 Minuten ab Vorbereitung ab. Ein lokales `approve` ist kein
KIX-Geschäftsrequest. Ein Timeout bei der eigentlichen Ausführung bedeutet hingegen nicht,
dass nichts geschrieben wurde. Keine blinde Wiederholung, keinen Ersatzplan als Retry
und keine Pending-Dateien löschen. Zuerst den tatsächlichen Zustand klären.

## Einordnung

Die Trennung schützt den einfachen Rechercheeinsatz und erhält den bestehenden kontrollierten
Writer-Vertrag. Der Gegenpunkt ist real: Wer beide Funktionen benötigt, hat heute noch zwei
unterschiedlich bequeme Einrichtungswege. Ein vollständiges Writer-Paket braucht einen eigenen
Dialog für Profile, private Ablage und unabhängige lokale Freigabe. Das ist ein offener
Produktpunkt, keine Aufgabe, die Anwender durch Suchen lösen sollen.

Geplanter vereinfachter Weg: [Writer-Paket und lokale Freigabe für 0.28](writer-workbench-design.md).
Das ist ein Entwurf, noch kein installierbares Paket.
