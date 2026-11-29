# Codex: KIX lesend über STDIO testen

Dieser Weg nutzt dieselbe Core-Installation wie die Entwicklung, aber keinen Claude-
Erweiterungsordner. Er ist ein belegter Kompatibilitätstest, noch kein eigenständiger
Endanwender-Installer. Ein privates Leserprofil hält Zugangsdaten aus Startbefehlen und
Codex-Konfiguration heraus. Geschäfts-Schreibfunktionen bleiben gesperrt.

## 1. Vorbereiten

- Geprüfter Checkout mit `uv sync --locked --no-dev` und ausführbarem
  `.venv/bin/kix-mcp-server`; für den belegten Pilot Version 0.30.0.
- Privater Kontext `.kix-contexts/codex-read` mit Modus 0700 und einer lokal ausgefüllten
  `reader.env` mit Modus 0600. Format und zulässige Schlüssel stehen unter
  [Recherchekontexte](customer-contexts.md). Kein Profil überschreiben oder Symlinks verwenden.
- Bestehendes KIX-Lesekonto, erreichbare HTTPS-API und passende Serverrechte.

Passwort nur lokal in der privaten Datei eingeben, nicht in Chat, `--env`-Argumente oder Git.
Die Datei ist keine vom Modell frei auswählbare Kontosammlung. Geerbte Writer-/Seed-Flags
heben die Sperre dieses Recherchekontexts nicht auf.

## 2. Den tatsächlichen Codex-Befehl verwenden

`command -v codex` zeigt, ob die CLI im Terminal-Suchpfad liegt. Beim geprüften macOS-Pilot
war das nicht der Fall. Die vorhandene CLI ließ sich über folgenden vollständigen Pfad starten:

```text
/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex
```

Dieser Pfad ist installationsabhängig. Nicht voraussetzen, dass jede Codex-Installation ihn
verwendet. Wenn er bei dir nicht existiert, den tatsächlich installierten CLI-Pfad ermitteln;
für diesen Test ist keine pauschale PATH- oder Shellkonfigurationsänderung erforderlich.

## 3. Als eigenen MCP-Server registrieren

Im Repositoryroot ausführen, nachdem das private Leserprofil vorhanden ist. Der Name
`kix-read-test` sollte für diesen Test neu sein; vorhandene gleichnamige Einträge zuerst prüfen.

```sh
/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex \
  mcp add kix-read-test \
  --env "KIX_MCP_CONTEXT_DIR=$PWD/.kix-contexts/codex-read" \
  --env 'KIX_MCP_MODULES=["connection","tickets","assets"]' \
  -- "$PWD/.venv/bin/kix-mcp-server"
```

Die bestätigte Registrierung legt einen globalen Codex-MCP-Eintrag an. Sie ist noch kein
Serverstart oder Verbindungstest. Die Startargumente enthalten nur Modul-/Pfadauswahl,
keine Zugangsdaten. Der Prozess braucht bei jedem Start Zugriff auf die gewählte Installation
und den privaten Kontext; Umbenennen/Löschen dieser Pfade unterbricht den Anschluss.

## 4. Neuer Codex-Chat, begrenzter Auftrag

Einen neuen Chat öffnen, bei fehlender Servererkennung die App vollständig neu starten.
Auftrag:

> Verwende ausschließlich den MCP-Server kix-read-test. Rufe zuerst server_info auf.
> Erwartet: Version 0.30.0, Kontext codex-read und blockierte Geschäfts-Schreibzugriffe.
> Wenn das passt, rufe kix_check_connection auf und lies anschließend höchstens drei
> Tickets und drei Assets. Keine Schreibtools, Shell-Ersatzabrufe oder Konfigurations-
> änderungen. Bei einem Fehler stoppen.

Erwartung: explizite Tool-Erkennung, passende lokale Diagnose, begrenzte Endpunktprobe und
erste Ticket-/Assetseite. Authentifizierung und Abmeldung erzeugen/beenden KIX-Sessions;
keine Aussage globaler Nebenwirkungsfreiheit. count beschreibt nur die gelieferte Seite,
keinen Gesamtbestand und keine vollständige Berechtigungssicht.

## Belegt und offen

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

Noch offen: eigenständige Installation ohne Repository, Windows, Schreibbetrieb in Codex,
weitere Clients, vollständige Funktions-/Editionsrechte und Mandanten-/Kundentrennung.

Zum späteren Entfernen nur dieses Testeintrags unterstützt die CLI `mcp remove kix-read-test`.
Das private Leserprofil und andere MCP-Einträge bleiben dabei getrennt zu behandeln.

## Quellen

[Offizielle Codex-MCP-Anleitung](https://learn.chatgpt.com/docs/extend/mcp?surface=cli),
lokal geprüfte CLI-Hilfe (`mcp add --help`) und Betreiberbericht im
[Integrationsnachweis](integration-validation.md). Keine automatische Übernahme von
Claude-Zugangsdaten oder Änderungen an bestehenden Claude-Profilen.
