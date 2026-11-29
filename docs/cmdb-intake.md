# Lokaler CMDB-Import-Check 0.20

> Historisches Integrationsbeispiel/Kompatibilität0.20–0.22; kein allgemeiner Produktvertrag.
> Maßgeblich ist die [Produktgrenze](project-boundaries.md). Bestehende Schutzregeln bleiben gültig.

`kix-cmdb inspect <datei.json>` prüft den **neuen normalisierten Exportvertrag 1**.
`inspect` ist kein direkter Import beliebiger Skill-Dateien. Seit 0.21 gibt es einen
[expliziten Systemanalyse-YAML-Adapter](cmdb-systemanalyse-bridge.md) mit zusätzlichem
Herkunftsreview; Audit-/Kali-Adapter bleiben offen. `inspect` selbst: kein KIX-Zugriff, keine Credentials, keine
Scans, Dateienänderungen oder Asset-/Ticket-/FAQ-Vorschläge/-Schreiboperationen.

```sh
uv run --frozen kix-cmdb inspect docs/examples/cmdb-manifest.json
```

Das [synthetische Beispiel](examples/cmdb-manifest.json) liefert 3 Facts, davon einen als
gesehen deklariert (G), eine Nutzerangabe (A), einen offenen Wert (O), keine Beziehungen.
Zusätzlich werden Dateidigest, Quellenart und Erhebungsstatus ausgegeben.
`review_required` bleibt **true**, `ready_for_write` bleibt **false**, auch bei vollständigem
Lauf und vollständig deklarierten Facts. G beweist nicht, dass die Aussage stimmt.

## Vertrag

Vollständige Grenzen: [Entwurf/Spec](superpowers/specs/2026-11-29-cmdb-intake-design.md).
Alle Objektfelder sind strikt; unbekannte Schlüssel werden abgewiesen. Version muss Integer 1
sein. Quellenarten audit/systemanalyse/kali nutzen denselben Vertrag, keine freie Parserwahl.
source.reference ist ein bloßer Bezeichner, kein Auftrag zum Öffnen von Dateien/URLs.
revision identifiziert die Quelle, input_sha256 die tatsächlich geprüften Bytes.

Für G/A-Facts sind Quelle und ISO-Zeit mit Zeitzonenoffset Pflicht; das ist eine neue
Exportanforderung. Ein bisheriger Freitextnachweis wie „G (Audit)“ enthält diese Angaben
nicht automatisch. Sie dürfen weder aus Dateidatum noch aus einem anderen Feld geraten werden.
O wird zu null, niemals zum Text „O“, zu einem leeren String oder zum Löschauftrag.

Fact-Namen sind auf die in der Spec genannten Stammdaten-/Betriebsfelder begrenzt.
Textwerte <=2000 Zeichen, Listen 1–16 Elemente, maximal 100 Facts und 100 Beziehungen.
Beziehungen sind quellenneutrale Deklarationen; keine KIX-Linktypen/-Schreibfunktionen.
Quellenidentität namespace/key ist keine KIX-ID. Doppelte Facts/Kanten und Selbstkanten
werden abgewiesen. Namen/IP/MAC ergeben keinen automatischen Bestandsabgleich.

## Teilbefunde und Exitcodes

- `source_run_status=complete|partial|failed` bleibt in der Ausgabe sichtbar.
- Exit 0: Format gültig; keine Aussage über erfolgreiche Erhebung, Richtigkeit,
  Vollständigkeit, KIX-Kompatibilität oder Schreibfreigabe.
- Exit 2: Datei/JSON/Vertrag ungültig oder nicht lesbar; kontrollierte Meldung nach STDERR.
- STDOUT enthält nur Prüfsummen, Kategorien und Zähler; keine Namen, Werte, Quellenpfade,
  Quellrevisionen, Beziehungen oder rohen Validierungsfehler.

## Dateigrenzen

Nur reguläre UTF-8-JSON-Dateien mit `.json`-Endung, <=1 MiB. Finaler Symlink wird
abgewiesen; Descriptor nonblocking öffnen und regulären Dateityp prüfen, damit FIFO nicht
wartet. Keine atomare Absicherung sämtlicher Elternpfade behaupten. JSON-Duplikate auch
in Unterobjekten, NaN/Infinity und ungültige Strukturen werden abgewiesen. Keine Python-
Imports/eval, YAML-Tags, externen Includes oder Shells. Diese Grenze gilt für inspect;
das gesonderte compare lädt Netzwerk-/Lesekonfiguration ausschließlich bei explizitem Aufruf.

inspect schreibt keine Ablage; die zusätzlichen Export-/Reportoptionen aus 0.21 erzeugen
private neue Dateien. Eingangsdateien können trotz Feldbegrenzung vertrauliche
Daten enthalten; keine automatische Geheimniserkennung. Lokale Exporte privat unter dem
ignorierten `.kix-cmdb-intake/` halten und nicht als echte Fixtures committen.

## Folgephase

KIX ist laut Nutzerentscheidung die maßgebliche CMDB. GitLab bleibt Nachweisablage,
CI-YAML höchstens Export/Snapshot. 0.21 vergleicht explizit gebundene Assets und tatsächliche,
lokal freigegebene Definitionspfade lesend. Automatische Identitätsauflösung, Schreibvorschau-
Anbindung und Einzelfreigabe bleiben Folgeschritte. Aktuelle Auswertung und Grenzen:
[cmdb-skill-integration.md](cmdb-skill-integration.md).
