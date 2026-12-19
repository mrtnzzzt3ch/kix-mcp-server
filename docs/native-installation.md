# Native Einrichtung unter Linux und macOS

Der Core läuft lokal über STDIO mit einem MCP-Client. Dieser Weg benötigt keinen
Claude-Desktop-Paketdialog und keinen macOS-Launcher. Ein Linux-GUI-/MCPB-Nachweis wird
nicht behauptet. Für KIX zuerst [getrennte Konten und Rechte](kix-account-setup.md) einrichten.

## Erster Einrichtungscheck

Ab v0.36 im privaten Arbeitsordner der bestehenden Lesekonfiguration ausführen. Verwende
`kix-cmdb` aus derselben Installation wie den Server (bei Bedarf den absoluten Pfad):

```sh
kix-cmdb check-setup --profile /absoluter/pfad/cmdb-profile.json --live
```

`--profile` weglassen, wenn die Konfiguration bereits `KIX_CMDB_PROFILE` übergibt oder ohne
gemeinsames Profil arbeitet. Ohne `--live` prüft der Befehl die Datei und startet den
installierten Core über echtes STDIO im Diagnosemodus, ohne sich bei KIX anzumelden. Mit `--live` folgt die
begrenzte KIX-Verbindungsdiagnose unter dem lokalen Lesekonto. Der Befehl legt keine
Geschäftsobjekte an und verändert keine Einstellungen.

`local_ready` bestätigt den lokalen Core-Start. `read_ready` bestätigt die ID-Proben für
Ticket- und Asset-Sammlungen. Ein HTML-403 kann als Hinweis auf einen HTTP-Gateway-Block
gemeldet werden. Der Kurzbericht enthält Status, Uhrzeit und gegebenenfalls API-Hostname,
aber keine Rohantworten, Zugangsdaten oder Objektwerte. Gib bei einem Zugriffshindernis
diesen Bericht an den zuständigen Betreiber weiter. Die Prüfung umfasst weder die
Konfiguration eines bestimmten MCP-Clients noch die Rechte auf ein einzelnes Objekt.

## 1. Laufzeit und Projekt installieren

Git und uv gemäß der [offiziellen uv-Installation](https://docs.astral.sh/uv/getting-started/installation/)
bereitstellen. Die folgenden POSIX-Shell-Befehle gelten für Linux und macOS:

```sh
git clone https://github.com/mrtnzzzt3ch/kix-mcp-server.git
cd kix-mcp-server
uv python install 3.13
uv sync --locked --no-dev
```

Für reproduzierbare Betreiberinstallationen einen geprüften Release-Tag auschecken,
bevor `uv sync` ausgeführt wird. `--no-dev` installiert keine Entwicklungswerkzeuge
und keinen optionalen Systemanalyse-Beispieladapter. uv verwaltet die lokale `.venv`;
kein systemweites pip oder root erforderlich. Erstinstallation benötigt Registry-/
Python-Downloads. [uv-Projektbetrieb](https://docs.astral.sh/uv/guides/projects/).

## 2. Private Konfiguration und fester Startort

Installation und private Konfiguration getrennt halten. Beispielpfade nach Bedarf ändern:

```sh
umask 077
mkdir -p "$HOME/.config/kix-mcp-server"
chmod 700 "$HOME/.config/kix-mcp-server"
```

Im privaten Konfigurationsordner `.env` mit `KIX_BASE_URL` (HTTPS-Adresse bis `/api/v1`),
`KIX_USERNAME` und `KIX_PASSWORD` lokal erstellen; vorhandene Dateien nicht überschreiben.
`chmod 600 .env` im richtigen Ordner ausführen. Keine Secrets in Chat, Shellargumenten
oder Git. TLS-Verifikation bleibt aktiv; bei privaten Zertifikaten die Vertrauenskette
korrekt einrichten, keine Verifikation abschalten.

`.env` und `.env.write` werden **relativ zum aktuellen Arbeitsverzeichnis** gelesen.
Befehle wie `kix-cmdb check-setup` und die Freigabe-CLIs deshalb aus dem privaten
Konfigurationsordner starten (`cd "$HOME/.config/kix-mcp-server"`), sonst fehlt die
Konfiguration. Das Passwort lässt sich ohne Shellargument und ohne Verlaufseintrag
verdeckt abfragen:

```sh
cd "$HOME/.config/kix-mcp-server"
read -rp 'KIX-Leser Benutzername: ' U && read -rsp 'KIX-Leser Passwort: ' P && echo
printf 'KIX_BASE_URL=https://kix.example.invalid/api/v1\nKIX_USERNAME=%s\nKIX_PASSWORD=%s\n' "$U" "$P" > .env
unset U P; chmod 600 .env
```

Lange Passwörter nicht an einer seriellen oder Web-Konsole einer VM blind abtippen, wenn
dort kein Einfügen möglich ist: Tippfehler zeigen sich erst als Anmeldefehler. Besser per
SSH vom eigenen Rechner auf die Maschine gehen und das Passwort an der verdeckten Abfrage
einfügen. Eine vorhandene private `.env.write` kann per `scp` übertragen werden, ohne dass
Werte angezeigt werden.

Einen privaten Launcher `start-kix.sh` mit **eigenen absoluten Pfaden** erstellen:

```sh
#!/bin/sh
cd /home/USER/.config/kix-mcp-server || exit 1
exec /home/USER/apps/kix-mcp-server/.venv/bin/kix-mcp-server
```

Unter macOS entsprechend `/Users/USER/...` verwenden. `chmod 700 start-kix.sh`.
Das feste Arbeitsverzeichnis bestimmt Legacy-dotenv und lokale Write-Ablagen. Es darf
bei Updates nicht still wechseln. STDOUT gehört ausschließlich dem MCP-Protokoll.

Optional das gemeinsame [CMDB-Profil](cmdb-profile.md) lokal prüfen und im Launcher
mit `KIX_CMDB_PROFILE` auswählen. Die Zugangsdaten bleiben getrennt.

## 3. MCP-Client anbinden und Diagnose

Im lokalen MCP-Client einen STDIO-Server mit dem absoluten Launcherpfad als `command`
eintragen; keine Passwörter in `args`. Beispiel für Clients mit `mcpServers`-Schema:

```json
{"mcpServers":{"kix":{"command":"/home/USER/.config/kix-mcp-server/start-kix.sh"}}}
```

Das konkrete Clientformat prüfen. Für Modulauswahl setzt der Client oder Launcher
`KIX_MCP_MODULES` als Prozessvariable, z.B. `["connection","assets"]`;
[diese Auswahl](modules.md) gehört nicht in `.env` und verleiht keine Rechte.

Nach Start Discovery und `server_info` ausführen: kein KIX-Zugriff. Ein direkt im Terminal
gestarteter Server wartet ohne MCP-Client; das ist kein Verbindungsfehler.
`kix_check_connection` erst bewusst aufrufen: erzeugt/beendet eine Lesesession und prüft
feste Endpunkte. Erfolg beweist keine Writer-/Einzelobjektrechte.
[Fehlerhilfe](connection-diagnostics.md): absolute Pfade, Ausführbarkeit, Arbeitsverzeichnis,
DNS, Zertifikate und redigierte Fehlermeldung prüfen, keine Rohlogs mit Secrets teilen.

Meldet `check-setup --live` `possible_http_gateway_denial`, liegt der Block meist vor KIX:
Ein Reverse-Proxy (z.B. nginx auf der Firewall) kann den API-Namen per IP-Zugriffsliste
auf bestimmte Quelladressen beschränken – auch an einer einzelnen Location statt am Server.
Das Proxy-Fehlerprotokoll zeigt dann `access forbidden by rule` mit der Quelladresse. Neue
Rechner müssen dort gezielt (und bei Testmaschinen befristet) zugelassen werden.

## 4. Optionaler Writer und unabhängige Freigabe

[CLI-Writer](write-setup.md) mit separater privater `.env.write` im festen Arbeitsordner
konfigurieren. Nur konkret benötigte Operationen und geprüfte Klassen/Felder/Status erlauben.
Schreibfähige Prozesse nicht mit dem rein lesenden `KIX_MCP_CONTEXT_DIR` kombinieren.
Der Hauptschalter `KIX_WRITE_ENABLED` steht standardmäßig auf `false`; ohne `true` meldet
`kix_prepare_ticket` „MCP ticket writing is disabled locally.“ Nach einem Test wieder auf
`false` setzen. Neben Zugangsdaten verlangt die Ticketanlage
`KIX_WRITE_NOTE_CHANNEL_ID`, `KIX_WRITE_AGENT_SENDER_TYPE_ID` sowie die Zulassungslisten
`KIX_WRITE_ALLOWED_QUEUE_IDS`, `…_STATE_IDS`, `…_PRIORITY_IDS` und `…_TYPE_IDS`
([Einrichtung](write-setup.md)).

Assetvorschläge außerhalb des MCP-Clients im Terminal mit dem installierten CLI prüfen:

```sh
cd /home/USER/.config/kix-mcp-server
/home/USER/apps/kix-mcp-server/.venv/bin/kix-asset-write show --plan-id PLAN_ID
/home/USER/apps/kix-mcp-server/.venv/bin/kix-asset-write approve --plan-id PLAN_ID --sha256 SHA256
```

Die CLI-Syntax und tatsächliche vollständige Vorschau prüfen; Freigabe bleibt eine
unabhängige menschliche Einzelentscheidung. Erst danach das passende MCP-Ausführungstool.
Für Tickets analog `kix-write`. `kix-write approve` fragt nicht zusätzlich nach **ja**:
Die Freigabe ist das bewusste Ausführen des Befehls mit Plan-ID und SHA-256 nach `show`.
Pläne verfallen nach 15 Minuten. Kein automatisches Freigeben und kein macOS-`.command`
erforderlich. Private Pläne/Freigaben/Pending behalten; unklare Ergebnisse nicht wiederholen.

## 5. Updates und Rückweg

Server stoppen, privaten Konfigurations-/Planbestand unverändert sichern, den nächsten
geprüften Release-Tag im sauberen Checkout auswählen und `uv sync --locked --no-dev`
ausführen. Danach denselben Launcher und dieselben privaten Pfade nutzen. Bei offenem
Pending zuerst Ausgang klären; kein älteres Programm mit inkompatiblen Plänen betreiben.
Rollback der Software ist kein Rücksetzen von KIX-Änderungen.

## Nachweisgrenze

Automatisierte Ubuntu-/macOS-Prüfungen sind getrennt von nativer Erstinstallation mit
realem MCP-Client, GUI und KIX zu betrachten. Der lokale Entwicklungsrechner ist macOS;
kein erreichbarer Linux-Docker-Daemon für einen zusätzlichen lokalen Erstinstallationslauf.
Tatsächliche CI-Ergebnisse siehe [Integrationsnachweis](integration-validation.md).
Native Erstinstallation, Live-Lesen und eine freigegebene Ticketanlage unter Ubuntu 24.04
wurden am 19.12.2026 mit v0.37.0 nachgewiesen
([Linux-Abnahme L2](integration-validation.md#linux-betreiberabnahme-l2-19122026));
ein realer MCP-Client unter Linux (L3) steht noch aus.


Für0.31 ist die automatisierte installierte Core-Runtime ohne Dev-Paket auf Ubuntu und
macOS erfolgreich: echte STDIO-Discovery, synthetische Katalog-/Schema-/Prüfaufrufe und
unabhängiges CLI-show/approve. [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47149339180).
Dies ist weiterhin keine native Betreiber-/GUI-/Live-KIX-Abnahme.


Für0.32 umfasst die installierte Core-Runtime-Prüfung zusätzlich einen echten STDIO-
Aufruf von `kix_identify_asset` mit synthetischen Schema-/Such-/Versionsdaten. Ubuntu und
macOS erfolgreich: [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47166513295).
Das ist kein Live-KIX- oder GUI-Nachweis; lokale Identity-/Wertprofile bleiben explizit.


Für0.33 enthält die installierte Core-Runtime ohne Dev-Paket zusätzlich Auswahlabfrage,
Vorbereitung eines typisierten Katalogwerts und unabhängiges CLI-show/approve; bisherige
Textpläne werden daneben geprüft. Ubuntu und macOS erfolgreich:
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47183120973).
Kein produktiver KIX-/GUI-/Betreiberpilot und keine automatische Profilaktivierung.

Für0.34 umfasst die installierte Core-Runtime zusätzlich den echten STDIO-Aufruf von
`kix_identify_asset_by_number` mit verpflichtendem String, erhaltener führender Null und
strikter Integer-Abweisung. Ubuntu und macOS erfolgreich:
[main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/47688369417).
Synthetische Prüfung, kein Live-KIX- oder GUI-Nachweis des neuen Werkzeugs.
