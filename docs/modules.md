# KIX-Funktionsmodule0.25

Die Modulauswahl legt beim Start fest, welche MCP-Werkzeuge angeboten und aufrufbar sind.
Nur gewählte Toolmodule werden importiert. Namen, Argumente, Antwortmodelle und Annotationen
bestehender Werkzeuge bleiben erhalten; die Modulauswahl selbst ergänzt keine KIX-Endpunkte.

Ab 0.40 bietet das Modul `tickets` zusätzlich das Werkzeug `kix_list_ticket_catalogs`:
48 statt 47 Werkzeuge.

Ohne Einstellung bleibt der Umfang von47 Werkzeugen ab0.34 (0.33:46;0.32:45;0.31:44; zuvor39) erhalten; Opt-in-Module zählen nicht dazu. Eine explizite
Liste bietet genau diese Module, zusätzlich immer server_info. Eine leere Liste bietet
nur die lokale Diagnose. Nicht ausgewählte Werkzeuge fehlen sowohl in Discovery als auch
im Tool-Lookup; sie sind über MCP nicht versteckt aufrufbar.

## Prozesseinstellung

KIX_MCP_MODULES ist eine JSON-Liste im **Prozessenvironment**. Sie wird bewusst nicht aus
.env gelesen: Serverstart und server_info laden keine KIX-Zugangsdaten. Eine Änderung der
Auswahl wird nach einem Neustart des MCP-Prozesses wirksam; keine Änderung laufender Server.

Beispiel: Ticket- und Asset-Recherche ohne angebotene Schreibwerkzeuge:

```sh
KIX_MCP_MODULES='["tickets","assets"]' uv run --frozen --no-dev kix-mcp-server
```

Weitere Beispiele:

```sh
# Nur lokale Diagnose, keine KIX-Werkzeuge:
KIX_MCP_MODULES='[]' uv run --frozen --no-dev kix-mcp-server
# Nur Asset-Recherche einschließlich freigegebener einfacher Attribute/Schema:
KIX_MCP_MODULES='["assets"]' uv run --frozen --no-dev kix-mcp-server
```

Für Claude Desktop im bestehenden Servereintrag die env-Einstellung ergänzen, vorhandene
Einträge beibehalten:

```json
"env": {
  "KIX_MCP_MODULES": "[\"tickets\",\"assets\"]"
}
```

Keine Zugangsdaten ergänzen oder bestehende Konfigurationsdatei durch dieses Fragment
ersetzen. Das ist noch kein fertiger Konfigurationsdialog/MCPB-Installer.
Die interne Python-Komposition unterstützt create_server(modules=("tickets", "assets"));
diese explizite Auswahl hat Vorrang vor der Prozessvariable, auch wenn deren Inhalt ungültig ist.

Unbekannte/duplizierte Namen, Nicht-Strings, mehr als17 Einträge, CSV, Wildcards, null,
fehlerhaftes oder übermäßig verschachteltes JSON führen zu kontrolliertem Startabbruch.
Kein Rückfall auf alle Module. main meldet nur einen bereinigten Fehler auf STDERR,
endet mit Code2 und startet keinen STDIO-Transport. Rohwerte werden nicht ausgegeben.
Eine nicht gesetzte Variable ist der kompatible Standard; [] ist bewusst etwas anderes.

## Feste Module

Die Eingabereihenfolge beeinflusst die kanonische Werkzeugreihenfolge nicht.
server_info ist keinem optionalen Modul zugeordnet und bleibt immer vorhanden.

| Modul | Werkzeuge zusätzlich zur Diagnose | Umfang |
| --- | ---: | --- |
| connection | 1 | Verbundene Endpunktprobe |
| tickets | 4 | Liste, Einzelabruf, Suche, begrenzte Artikel |
| ticket_attachments | 1 | Anhangsmetadaten, weiterhin separat gegated |
| ticket_history | 2 | Historie und Zeitleiste |
| assets | 10 | Liste/Suche/Details, Schema, erlaubte Attribute und getrennt gegatete Kataloge |
| contacts | 4 | Kontaktrecherche und expliziter Ticketkontakt |
| organisations | 4 | Organisationsrecherche und Kontaktmitgliedschaften |
| ticket_asset_links | 2 | Bestehende Ticket–Asset-Verknüpfungen in beiden Richtungen |
| faq | 3 | FAQ-Liste/Suche/Details, weiterhin separat gegated |
| faq_categories | 2 | Kategorien lesen |
| ticket_create | 2 | Ticketvorschau und genehmigte Anlage |
| ticket_notes | 2 | Interne Notizvorschau und genehmigte Ergänzung |
| ticket_states | 2 | Statusvorschau und genehmigter Wechsel |
| asset_create | 3 | Assetvorschau und genehmigte Anlage |
| asset_update | 3 | Änderungsvorschau und genehmigte Aktualisierung |
| asset_links (opt-in) | 1 | [Asset–Asset-Verknüpfungen](asset-relations.md); nicht im Standard |
| link_writes (opt-in) | 4 | [Verknüpfungen anlegen/entfernen](link-writes.md) (F1); nicht im Standard |
| ticket_fields (opt-in) | 2 | [Ticketfelder ändern](ticket-field-changes.md); nicht im Standard, unveröffentlicht |

Opt-in-Module gehören nicht zur Standardauswahl und erscheinen nur, wenn sie in
KIX_MCP_MODULES bzw. der Python-Auswahl ausdrücklich genannt sind. Der Standardumfang
bleibt dadurch unverändert. Höchstens 18 Einträge sind zulässig.

## Sicherheits- und Funktionsgrenzen

Modulauswahl ersetzt weder KIX-Rollen noch lokale Feldprofile, Writer-Opt-ins oder eine
konkrete unabhängige Schreibfreigabe. Auswahl eines Schreibmoduls aktiviert keinen Writer.
FAQ-/Anhangsgates für bekannte GET-Nebenwirkungen bleiben unverändert; bloße Modulauswahl
ist keine Aktivierungsfreigabe. Explizite Rechercheprofile ohne Schreibmodule bieten deren
Werkzeuge überhaupt nicht an; der kompatible Standard bietet sie weiterhin standardmäßig
gesperrt an.

Es gibt keine automatische Modulabhängigkeit. Manche ausgewählten Werkzeuge lesen jedoch
intern mehrere belegte Objektarten: contacts enthält den Ticketkontakt, organisations
Kontaktmitgliedschaften, ticket_asset_links beide Linkziele; Zeitleisten benötigen Artikel
und Metadaten. connection prüft seine fünf festen Sammlungen unverändert, selbst wenn deren
Recherchemodule nicht ausgewählt sind. Für ein reines Assetwerkzeugset connection weglassen.
Die Auswahl ist **keine HTTP-Routenfirewall, Mandantentrennung oder Einschränkung aller
KIX-Objektzugriffe**. Rechte und Umfang eines gewählten Werkzeugs gelten wie dokumentiert.

Direkte Python-/CLI-Schreibwege werden durch die MCP-Auswahl nicht gesperrt; ihre eigenen
Gates/Approval-/Pending-Regeln bleiben unabhängig erforderlich. Keine automatische Konto-/
Kunden-/Profilwahl oder Rechteerhöhung. Die gewählte Discovery-Menge belegt keine tatsächlichen
KIX-Rechte. server_info bleibt unverändert und macht keine Aussage über KIX-Erreichbarkeit.

## Erweiterung und Nachweis

Neue Module werden ausdrücklich in der festen Registry und dem Namenstyp ergänzt, mit
Discovery-/Call-/Fehler-/Gate-Tests. Keine frei konfigurierbaren Pythonpfade, dynamischen
Entry-Points oder beliebigen Importnamen. Gemeinsame API-/Modellabhängigkeiten können auch
bei schlanken Toolprofilen weiterhin geladen werden; keine gemessene Speicher-/Startzeit-
oder Lastverbesserung behauptet.

Default-/Einzelmodul-/Teilprofil-, ungültige Konfigurations- und echte STDIO-Prozesstests
prüfen Verträge und Fehlergrenzen. Ein frischer Diagnoseprozess lädt keine eigenen API-,
Seed-, Adapter- oder anderen Toolmodule. Kundenkontexte und eine bequemere Installation
sind weiterhin separate nächste Etappen. Das Legacy-Beispielpaket0.1.1 ist für Host0.24/0.25
freigegeben und unverändert formatgetestet;0.1.0 war auf Host0.24 begrenzt.

## Recherchekontexte ab0.26

[Prozessgebundene private Kontexte](customer-contexts.md) sind unabhängig von Modulauswahl.
Auch ausdrücklich angebotene Schreib-/FAQ-/Anhangswerkzeuge bleiben in diesem neuen Modus
vor Auth gesperrt. Ohne Kontext gelten die bisherigen Opt-ins. server_info kann zusätzlich
eine technische Kontextkennung ausgeben; weder Discovery noch diese Kennung belegen KIX-Kundenrechte.

Ab0.31 ergänzen asset_create/asset_update jeweils eine nicht persistierende
[Vorschlagsprüfung](asset-discovery-and-validation.md). Sichtbarkeit ersetzt keine Opt-ins.

Ab0.32 enthält assets zusätzlich die separat freizugebende [Identifikationshilfe](asset-identification.md).

Ab0.33 enthält assets die [gebundene Auswahlabfrage](asset-catalog-selections.md).
Vorhandene Asset-Prepare-/Validate-Werkzeuge akzeptieren zusätzlich typisierte einzelne Auswahlwerte.
