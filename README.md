# kix-mcp-server

**KIX in deinem MCP-Client nutzen:** Tickets recherchieren, Assets nachschlagen und
Kundenbeziehungen verstehen. Ein unabhängiger Server für KIX 18, entwickelt mit Blick auf Start und Pro;
kein offizielles KIX-Produkt.

## Den passenden Einstieg wählen

| Ausgangslage | Direkt zur Anleitung |
| --- | --- |
| KIX-Konten und Rollen müssen noch eingerichtet werden | **[KIX vorbereiten: Leser, Writer und Rollen](docs/kix-account-setup.md)** |
| KIX ist bereits per Claude-JSON eingerichtet | [Alten Eintrag sichern und zum Paket wechseln](docs/claude-migration.md) |
| Ich richte KIX erstmals ein und möchte lesen | [KIX-Paket installieren](docs/package-dialog.md) |
| Ich möchte Tickets oder Assets schreiben | [Schreiben im Paketdialog einrichten](docs/package-dialog.md) |

**Ab 0.30.0 gibt es ein gemeinsames Paket „KIX“:** Recherche ist der Standard,
Schreiben optional. Die gesamte Einrichtung erfolgt im Erweiterungsdialog. Nur konkrete
Vorschläge werden weiterhin unabhängig im lokalen Terminalhelfer freigegeben.
[Von zwei Paketen umsteigen](docs/package-dialog.md#von-den-zwei-bisherigen-paketen-umsteigen).

## Schnell zum ersten Ergebnis

Für **Linux und macOS mit einem lokalen STDIO-Client**:
[Native Einrichtung Schritt für Schritt](docs/native-installation.md).

Für **Claude Desktop auf macOS** gibt es ab **0.28.0** ein lokales Installationspaket.
KIX-Adresse und Lesekonto trägst du in einem Dialog ein. Kein Git-Checkout und keine
Bearbeitung der Claude-JSON-Datei nötig. Die JSON-Klammern dürfen heute zu Hause bleiben.

**Vor der Installation:** [Lesekonto und optionales Schreibkonto in KIX anlegen und Rollen
zuordnen](docs/kix-account-setup.md). Ein persönliches Administratorkonto ist dafür kein Ersatz.

1. Das Paket `kix-mcp-server-0.41.0.mcpb` von der
   [Downloadseite](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.41.0)
   herunterladen. Gibt es inzwischen eine neuere Version, steht sie auf der
   [Seite des neuesten Releases](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/latest).
2. In Claude unter **Einstellungen → Desktop-App → Erweiterungen → Erweiterte
   Einstellungen → Erweiterung installieren** die `.mcpb`-Datei wählen.
3. HTTPS-API-Adresse, eigenes KIX-Lesekonto und technische Verbindungskennung eintragen.
4. In einem neuen Chat `server_info` aufrufen lassen. Das prüft den lokalen Server.
   Anschließend `kix_check_connection` für einen begrenzten Verbindungstest aufrufen.

Die Menübezeichnungen können je nach Claude-Version abweichen. Netzwerk für die erste
Runtime-Installation, ein erreichbares KIX und ein gültiges TLS-Zertifikat sind erforderlich.
**[Installation und Fehlerhilfe](docs/installation.md)** ·
**[Erster Live-Pilot](docs/desktop-live-pilot.md)**

**Codex als weiterer Client:** [Getesteter lesender STDIO-Anschluss](docs/codex-read-pilot.md).
Der Pilot nutzt die bestehende Core-Installation; ein eigenständiger Installer bleibt offen.

## Was bereits geht

| Bereich | Möglichkeiten |
| --- | --- |
| Tickets | Suchen, Details, Artikel, Historie und Zeitleiste lesen |
| Assets / CMDB | [Klassen, Zustände und Schemata erkunden; Vorschläge prüfen](docs/asset-discovery-and-validation.md), [Identifikatoren vergleichen](docs/asset-identification.md), Assets suchen und [Text-/Katalogattribute](docs/asset-catalog-selections.md) kontrolliert verarbeiten, [Kontaktreferenzen](docs/asset-contact-references.md) opt-in lesen, [Verweise und Netzwerkanschlüsse](docs/asset-references-and-groups.md) opt-in schreiben |
| Kundenkontext | Kontakte, Organisationen und ihre vorhandenen Zuordnungen nachschlagen |
| Beziehungen | Bestehende Ticket–Asset-Verknüpfungen begrenzt auflösen |
| Wissensbasis | FAQ-Kategorien lesen; Artikel separat und mit Aktivierungsprüfung |
| Kontrolliertes Schreiben | Ticketanlage, interne Notizen, Statuswechsel, [Ticketfelder](docs/ticket-field-changes.md), [Verknüpfungen](docs/link-writes.md) und Asset-Versionen über getrennte Vorschau-/Freigabeabläufe |

Das **gemeinsame Desktop-Paket 0.41 bietet 52 Tools**. Recherche ist der Standard.
Ein gemeinsames [CMDB-Profil](docs/cmdb-profile.md) ist optional.
Schreiboperationen werden einzeln im Dialog aktiviert und benötigen zusätzlich die lokale
Freigabe jedes Vorschlags. FAQ-Artikel und Anhangsmetadaten bleiben im Paket gesperrt.
Details zu den erlaubten Funktionen und Profilen: [Paketdialog](docs/package-dialog.md).

Der normale Server bleibt über STDIO mit anderen MCP-Clients nutzbar. Funktionsmodule
sind wählbar. Externe Audit-, Monitoring-, Deployment- und ERP-Projekte bleiben eigenständig.
Ein URL-basierter Remote-Konnektor ist geplant; das Desktop-Paket ist eine lokale Erweiterung.

## Grenzen, die zählen

- Der Server respektiert die Rechte des verwendeten KIX-Kontos. Separate Konfiguration
  beweist keine Mandantentrennung innerhalb von KIX.
- Listen sind Seiten, keine garantierte Gesamtsicht. Fehlende Werte werden nicht erraten.
- Lesen erzeugt Anmeldesessions; FAQ-/Anhangs-GETs können zusätzlich bekannte
  Legacy-Migrationen auslösen und sind deshalb gesondert geschützt.
- Schreibfunktionen sind standardmäßig deaktiviert. Eine Aktivierung ersetzt keine
  konkrete unabhängige Freigabe; unklare Ergebnisse werden nicht blind wiederholt.
- KIX 18.38 wurde im dokumentierten Pilot geprüft. Eine vollständige, unabhängige
  Start-/Pro-Vergleichsmatrix steht noch aus.

**[Dokumentation nach Aufgabe](docs/index.md)** ·
[Kompatibilität](docs/compatibility.md) · [Roadmap](ROADMAP.md) ·
[Prüf- und Live-Nachweise](docs/integration-validation.md)

## Für Entwicklung und Betrieb aus dem Quellcode

Python 3.13 und [uv](https://docs.astral.sh/uv/) verwenden:

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```

Start: `uv run --frozen --no-dev kix-mcp-server`. Dieser Prozess wartet auf einen MCP-Client;
Claude startet ihn bei einer korrekt eingerichteten Verbindung selbst.
[Quellcode-Installation](docs/installation.md#aus-dem-quellcode) ·
[Entwickler-Werkzeugkasten und nächste Schritte](docs/developer-toolkit.md) ·
[Verbindliche Entwicklungsregeln](AGENTS.md)

## Lizenz und Mitarbeit

Der eigene Projektcode einschließlich des optionalen YAML-Beispiels steht unter
[Apache-2.0](LICENSE). Abhängigkeiten und KIX selbst behalten ihre jeweiligen Lizenzen;
die Projektlizenz erteilt keine KIX-Nutzungsrechte oder Markenfreigabe.
[Abhängigkeiten und Herkunft](THIRD_PARTY.md) · [Sicherheitsmeldungen](SECURITY.md) ·
[Veröffentlichungsprüfung](docs/publication.md).
