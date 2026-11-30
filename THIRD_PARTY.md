# Herkunft und Abhängigkeiten

Der eigene Code dieses Repositories einschließlich `examples/systemanalyse-adapter` wird
unter Apache-2.0 veröffentlicht. KIX, MCP-Clients und unabhängig installierte Bibliotheken
werden dadurch nicht umlizenziert. Das Projekt ist kein offizielles KIX-Produkt.

## Paketgrenze

Das MCPB enthält ein eigenes Core-Wheel, Startcode, Manifest und einen Runtime-Lock.
Drittanbieterbibliotheken werden bei der Runtime-Installation aus der Paketregistrierung
bezogen, nicht als Bibliothekskopien im MCPB ausgeliefert. Das eigene Wheel und die
Quelldistribution enthalten den Apache-Lizenztext. Das optionale YAML-Beispiel wird als
separate Distribution mit demselben Lizenztext gebaut.

Direkte Laufzeitabhängigkeiten laut Paketmetadaten des geprüften macOS-Umfelds:

| Bibliothek | Lizenzangabe |
| --- | --- |
| FastMCP | Apache-2.0 |
| HTTPX | BSD-3-Clause |
| Pydantic / pydantic-settings | MIT |
| python-dotenv | BSD-3-Clause |
| PyYAML (nur optionales Beispiel) | MIT |

Transitive und Entwicklungsabhängigkeiten haben eigene Bedingungen; darunter ist
beispielsweise certifi mit MPL-2.0. Maßgeblich sind die jeweiligen Lizenztexte und die
konkret verwendete Version in `uv.lock`. Diese Tabelle ist kein vollständiges
Drittanbieter-Lizenzverzeichnis für andere Plattformen oder zukünftige Versionen.

## Externe Belege

Die API-Analyse verweist auf offizielle KIX-Dokumentation und gepinnte Backendquellen;
Dokumentationsbelege sind keine Freigabe zur Übernahme fremden Codes. Die Prüfung vom
30.11.2026 fand keine offensichtlichen eingebetteten KIX-Backendkopien oder vendorten
Bibliotheksbäume, ersetzt aber keine vollständige Herkunfts- oder Ähnlichkeitsanalyse.

Der MCPB-Validator lädt ein gepinntes offizielles Schema nur zur Prüfung. Das Schema wird
nicht im Paket ausgeliefert. Bei späterer Übernahme sind dessen tatsächliche Bedingungen
zu prüfen: Das [Upstream-Lizenzdokument am verwendeten Commit](https://github.com/modelcontextprotocol/mcpb/blob/70fe3b34cd6dff1b3bba046638edc72a6467a4fb/LICENSE)
enthält unterschiedliche Bedingungen für Codebeiträge und Dokumentation. Eine pauschale
MIT- oder Apache-Angabe für sämtliche Upstream-Inhalte wäre unzutreffend.

Vor künftiger Übernahme fremder Dateien müssen Herkunft, Lizenz und erforderliche Hinweise
geprüft werden. Ein projektspezifisches NOTICE wird erst bei tatsächlichem Bedarf ergänzt;
der Apache-Lizenztext allein verlangt kein erfundenes Drittanbieter-Attributionsverzeichnis.
