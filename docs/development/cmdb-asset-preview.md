# CMDB-Deltas als Asset-Vorschau 0.22

> Historisches Integrationsbeispiel/Kompatibilität0.20–0.22; kein allgemeiner Produktvertrag.
> Maßgeblich ist die [Produktgrenze](project-boundaries.md). Bestehende Schutzregeln bleiben gültig.
> Seit0.24 ist der YAML-Konverter [separat installierbar](source-neutrality.md).

`kix-cmdb prepare-update` überführt ausdrücklich ausgewählte Deltas in einen privaten,
noch nicht genehmigten `update_asset`-Plan. Es verwendet die vorhandene Asset-Schreibstrecke;
keine neue Geschäftsroute, automatische Anlage oder Änderung in KIX.

## Ablauf

1. [Systemanalyse-Export und Binding](cmdb-systemanalyse-bridge.md) prüfen. Quelle muss
   `complete` sein. Asset-ID/Nummer/Klasse/API-Ziel und tatsächliche Feldpfade explizit binden.
2. Einen frischen privaten Vergleich erzeugen:

   ```sh
   uv run --frozen kix-cmdb compare .kix-cmdb-intake/export.json \
     --binding .kix-cmdb-intake/binding.json \
     --report .kix-cmdb-intake/comparison.json
   ```

   Report lokal lesen: `same`, `unknown` und `not_provided` bleiben unverändert.
   `fill_candidate` darf ausdrücklich mit `fill`, `conflict` mit `replace_conflict`
   ausgewählt werden. Konflikte fachlich entscheiden; ein jüngerer Zeitstempel beweist
   keine bessere Quelle. G/A sind deklarierte Nachweise, keine unabhängig bestätigte Wahrheit.
3. Private `selection.json` erstellen (0600, keine Symlinks). Beispielstruktur, **Platzhalter
   ersetzen**, niemals als ausführbare Freigabe verstehen:

   ```json
   {
     "selection_version": 1,
     "manifest_sha256": "SHA-256 der exakten export.json-Bytes",
     "binding_sha256": "SHA-256 der exakten binding.json-Bytes",
     "comparison_sha256": "SHA-256 der exakten comparison.json-Bytes",
     "writer_login": "Login des getrennten Writer-Kontos",
     "decisions": {"model": "replace_conflict"}
   }
   ```

   Lokale Digests: `shasum -a 256 DATEI`. Höchstens 16 explizite Fact-Schlüssel;
   nur im Binding gemappte und im Leser- **und** Writer-Profil erlaubte einfache Attribute.
   Kein Clear durch leere Werte, keine Root-Namen-/Status-/Beziehungsänderungen.
   Report mit 0.22 neu erzeugen: Er enthält jetzt zusätzliche Metadaten-/Data-Hashes;
   alte 0.21-Reportdigests passen nicht zur neuen Vorbereitung.
4. Vorschau vorbereiten:

   ```sh
   uv run --frozen kix-cmdb prepare-update .kix-cmdb-intake/export.json \
     --binding .kix-cmdb-intake/binding.json \
     --selection .kix-cmdb-intake/selection.json
   ```

   Vor Auth werden die vorhandenen allgemeinen und Asset-Update-Opt-ins, Writer-Ziel,
   Login und Feldprofil geprüft. Standardmäßig sind diese Schalter aus; der Befehl aktiviert
   sie nicht. Bestehende getrennte `.env.write`-Konfiguration ist erforderlich, kein Fallback.
   Der Vergleich wird frisch wiederholt und muss exakt dem ausgewählten Report entsprechen.
   Anschließend prüft der Writer nochmals Identität, Metadaten, Version, Schema und rohe Data.
   Unterschiede zwischen Leser-/Writer-Sicht blockieren konservativ die Vorbereitung.
5. Ausgabe enthält nur Plan-ID, Digest, Ablaufzeit und Zähler. Privaten Plan lokal prüfen:

   ```sh
   uv run --frozen kix-asset-write show --plan-id PLAN_ID
   ```

   Show enthält Vorher-/Nachherwerte und ausgewählte Quellenprovenienz. Erst nach einer
   gesonderten konkreten Operationsfreigabe folgt die vorhandene lokale Genehmigung:

   ```sh
   uv run --frozen kix-asset-write approve --plan-id PLAN_ID --sha256 PLAN_DIGEST
   ```

   Die tatsächliche Ausführung erfolgt separat mit dem bestehenden MCP-Werkzeug
   `kix_update_asset`; `kix-cmdb` besitzt weder approve noch apply. Vorbereitung und
   Source-Review sind keine Live-Schreibfreigabe.

## Bindung und Grenzen

Input-/Report-/Auswahldigests, Source/Subject, ausgewählte Feldpfade und Evidence sind Teil
des genehmigten Plan-Digests. Bestehende Pläne ohne Provenienz behalten ihre Serialisierung.
Die vorhandenen 15 Minuten TTL, erneute Ziel-/Profilprüfung, persistentes Pending vor POST,
strenge Rückprüfung und historische Quittung gelten weiter. Unklare Ergebnisse niemals
mit einem Ersatzplan oder automatischem Retry umgehen. Execute prüft zusätzlich, dass
weder Root-Metadaten noch unselektierte Attribute im Intake-Payload verändert wurden.

Quelldateien werden bei der späteren Ausführung nicht erneut geöffnet: Genehmigt wird
der gespeicherte Snapshot. Neue Quelle verlangt neuen Vergleich, Auswahl und Vorschau.
Keine atomare Snapshot-/verteilte Sperrgarantie und keine globale Nebenwirkungsfreiheit.
Private Reports/Pläne können sensible Daten enthalten; nicht committen. Die CLI gibt
keine Werte aus, was keine automatische Geheimniserkennung ersetzt.

## Nachweis

Mock-End-to-End prüft Vorbereitung, verweigerte Ausführung ohne Approval, lokale Freigabe,
exakt einen synthetischen POST, Rückprüfung und Replay ohne weiteren POST. Drift, Tamper,
Pending, Feldgrenzen und Legacy-Digests sind getestet. Keine neuen MCP-Tools oder Argumente.
Am 29.11.2026 sind die lokalen allgemeinen/Asset-Update-Schalter aus; deshalb kein positiver
Live-Vorschauversuch und keine Live-Geschäftsänderung. Echter Systemanalyse-Lauf mit eigenen
Nachweisen und gegebenenfalls konkret freigegebener Änderung bleibt ein eigener Pilot.
