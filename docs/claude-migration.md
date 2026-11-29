# Vom bisherigen Claude-MCP-Eintrag zum Installationspaket

**Ab 0.30:** [Gemeinsames Paket und Umstieg von zwei Erweiterungen](package-dialog.md).
Die folgenden Sicherungsschritte gelten weiterhin für alte manuelle JSON-Einträge.

**Für bestehende Nutzer.** Wenn KIX schon über `claude_desktop_config.json` eingerichtet
ist, beginnt der Pakettest hier. Neue Nutzer ohne KIX-Eintrag überspringen diese Seite und
gehen direkt zur [Paketinstallation](installation.md#paket-installieren).

## Ziel und Ergebnis

Die bisherige Verbindung wird gesichert und aus der aktiven JSON-Konfiguration entfernt.
Danach installieren wir das gemeinsame Paket **KIX** und prüfen diese neue Verbindung eindeutig.
Andere MCP-Server und Claude-Einstellungen bleiben erhalten. Repository, `.env`, `.env.write`
und lokale Schreibjournale werden weder verschoben noch gelöscht.

**Vorher wissen:** Diese Umstiegsanleitung behandelt das Recherchepaket. Das separate
[Writer-Paket ab 0.28](writer-package.md) hat eine eigene Einrichtung. Wer bisher Schreibtools oder freigegebene
Asset-Attribute verwendet, erhält diese nicht automatisch über das Paket. Dafür bleibt der
[separate Einrichtungsweg für Schreibfunktionen](write-setup.md) verfügbar. Dieser Test ist
kein Ersatz für die bisherige vollständige Installation.

## 1. Claude vollständig beenden

Mit **⌘Q** beenden, nicht nur das Fenster schließen. Die folgende Änderung erst danach
vornehmen, damit Claude seine laufende Konfiguration nicht parallel zurückschreibt.

## 2. Alten Eintrag sichern und gezielt entfernen

Deine frühere Einrichtung heißt `kix` und startet `kix-mcp-server` über `uv`. Für genau
solche Einträge kann der folgende Befehl verwendet werden. Er verlangt Python3 auf dem Mac;
`/usr/bin/python3 --version` prüft dessen Verfügbarkeit. Fehlt Python3, in Claude vor dem
Beenden über **Einstellungen → Entwickler → Edit Config** den Dateipfad öffnen, die Datei
kopieren und ausschließlich den bisherigen Eintrag unter `mcpServers` entfernen.
Bei mehreren Einträgen Kommas beachten und JSON lokal validieren; keine Gesamtkonfiguration
in Chat oder Repository kopieren.

Diesen Block **als Ganzes in Terminal** kopieren, nicht in die JSON-Datei:

```sh
/usr/bin/python3 - <<'PY'
import datetime
import json
import os
import tempfile
from pathlib import Path

config = Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
if config.is_symlink():
    raise SystemExit("Abbruch: Konfigurationsdatei ist ein Symlink.")
original = config.read_bytes()
data = json.loads(original)
entry = data.get("mcpServers", {}).get("kix")
if not isinstance(entry, dict) or "kix-mcp-server" not in entry.get("args", []):
    raise SystemExit("Abbruch: Erwarteter kix-Eintrag nicht gefunden. Keine Änderung.")
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
backup = config.with_name(config.name + ".before-kix-package-" + stamp + ".bak")
fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "wb") as output:
    output.write(original)
del data["mcpServers"]["kix"]
fd, temporary = tempfile.mkstemp(prefix=".claude-config-", dir=config.parent)
with os.fdopen(fd, "w", encoding="utf-8") as output:
    json.dump(data, output, ensure_ascii=False, indent=2)
    output.write("\n")
os.replace(temporary, config)
print("Alter kix-Eintrag deaktiviert. Andere Einstellungen erhalten.")
print("Private Sicherung:", backup)
PY
```

Die Sicherung enthält möglicherweise Zugangsdaten anderer Verbindungen. Sie ist privat
(0600) und gehört nicht in Git oder Chat. Bei einer Abbruchmeldung nicht improvisieren:
Der aktive Eintrag wird erst nach erfolgreichem Lesen und Sichern geändert. Bei einem
Dateischreibfehler die Fehlermeldung prüfen; eine unvollständige temporäre Datei kann
zurückbleiben. Es wird keine KIX-Instanz kontaktiert.

## 3. Claude neu öffnen und Paket installieren

Die alte Verbindung `kix` sollte nicht mehr unter den lokalen MCP-Servern starten.
Nun [das Paket installieren](installation.md#paket-installieren). Das Lesekonto wird im
Paketdialog neu angegeben; bestehende `.env`-Dateien werden ausdrücklich nicht importiert.

Die eigene HTTPS-API-Adresse bis `/api/v1` verwenden, nicht einfach die Portaladresse
übernehmen. Passwort ausschließlich im vorgesehenen lokalen Feld eingeben.

## 4. Eindeutig das Paket prüfen

In einem **neuen Chat**:

> Rufe ausschließlich server_info der Erweiterung KIX Recherche auf.

Erwartet: passende Paketversion, deine Kontextkennung, `business_writes: blocked` und STDIO.
Die Version allein genügt nicht: Der alte Checkout kann dieselbe Version liefern.
Danach mit [Verbindung und erstem Objektabruf](desktop-live-pilot.md#vier-schritte-in-claude)
fortfahren. Fehlende Schreibtools sind im Recherchepaket beabsichtigt.

## Falls du zurück möchtest

Claude mit ⌘Q beenden. Solange seit Schritt 2 keine weiteren JSON-Änderungen vorgenommen
wurden, kann die private Sicherung die Konfigurationsdatei ersetzen; anschließend deren
Rechte mit `chmod 600` schützen. Bei zwischenzeitlichen Änderungen nur den gesicherten
`mcpServers.kix`-Eintrag in die aktuelle Datei zurückübertragen. Die Paket-Erweiterung in
Claude deaktivieren, bevor beide Verbindungen dieselben Toolnamen anbieten.
Keine Freigabejournale löschen und keine offenen Schreibpläne neu ausführen.

## Warum nicht beide gleichzeitig?

Ein paralleler Betrieb kann für fortgeschrittene Nutzer sinnvoll sein. Beim ersten Pakettest
macht er jedoch die Herkunft gleichnamiger Tools unnötig unklar. Deshalb testen wir hier mit
nur einer aktiven KIX-Verbindung und erhalten den alten Weg als private Sicherung.
