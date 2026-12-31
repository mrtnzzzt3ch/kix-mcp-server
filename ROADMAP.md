# Roadmap

Was als Nächstes kommt und was noch offen ist. Was es schon gibt, steht in
[Änderungen je Version](CHANGELOG.md), was geprüft wurde, im
[Integrationsnachweis](docs/development/integration-validation.md).

**Ziel:** KIX als führendes System für Tickets und CMDB über MCP nicht nur lesen, sondern pflegen, unter
macOS und Linux.

## Reihenfolge

Die Nummern sind feste Kennungen aus der bisherigen Planung.

| Nr. | Thema | Stand |
| --- | --- | --- |
| 0 | Ticket-Kataloge lesen | fertig (0.40.0) |
| 1 | Verknüpfungen schreiben | fertig, Restabnahme offen |
| 2 | Kontakte in Assets schreiben | fertig, Abnahme im Desktop-Paket offen |
| 3 | Ticketfelder ändern | fertig, nur der Prioritätswechsel ist live geprüft |
| 5 | Bestandsübernahme als durchgehender Anwendungsfall | abgenommen (31.12.2026), [Anleitung](docs/inventory-transfer.md) |
| 6b | Mehrere Vorschläge gemeinsam freigeben | fertig (0.41.0) |
| – | Dokumentation für neue Anwender neu geordnet | fertig (0.41.1) |
| – | Testdatengenerator, CMDB-Import und alte Einzelpakete entfernt | fertig (0.41.1) |
| – | Texte in Einstellungsdialog und Freigabehelfer vereinfacht | fertig (0.41.1) |
| **4** | **FAQ-Artikel schreiben** | als Nächstes; bekannte Nebenwirkungen von KIX zuerst belegen |
| **6** | **Stapelbetrieb ohne MCP-Client** | danach |

## Offen

**Abnahmen an einem Testsystem**

- [ ] Ticketfelder: Queue, Typ, Besitzer, Verantwortlicher und mehrere Felder in einem Vorschlag.
- [ ] Verknüpfungen im Desktop-Paket: Ticket–Asset anlegen, Entfernen.
- [ ] Kontakte in Assets über das Desktop-Paket.
- [ ] Ticketsuche nach Organisation mit Treffern; weitere Mitgliedschaften eines Kontakts.
- [ ] Abruf aus einem realen MCP-Client unter Linux.
- [ ] KIX Start und Pro unabhängig vergleichen.

**Stapelbetrieb (6).** Vorbereitete Vorschläge auch ohne Modell ausführen, damit ein externer Ablauf Assets
regelmäßig nachführen kann. Freigegeben wird weiterhin nie automatisch. Abgleichlogik, Quellformate und
Zeitplan bleiben im Anwenderprojekt ([Produktgrenze](docs/development/project-boundaries.md)).

- [ ] Entwurf mit Testsystem-Befund und offenen Entscheidungen.
- [ ] 6a: freigegebenen Vorschlag per Kommandozeile ausführen, mit denselben Prüfungen wie im MCP-Werkzeug.
- [ ] 6c: mehrere Assets aus einer lokalen Eingabedatei vorbereiten, auf dem
  [quellenneutralen Weg](docs/development/source-neutrality.md).
- [ ] Ablaufzeit im Stapelbetrieb einstellbar; Standard bleibt 15 Minuten.
- [ ] Live-Test und Abnahme.

**Weitere Funktionen, noch nicht beauftragt**

- [ ] Ungeklärte Status- und Feldänderungen an Tickets im Helfer abschließen.
- [ ] Weitere Feldarten in Assets.
- [ ] Verknüpfungstypen samt Richtungsnamen auflisten; KIX kann beim Abruf selbst Einträge anlegen, deshalb
  nur mit eigenem Schalter.
- [ ] Herkunft einer Änderung über MCP mitgeben.
- [ ] Volltextsuche in Artikeln; Anhänge.
- [ ] Freigabehelfer für Linux.
- [ ] Schreiben in getrennten Kundenverbindungen; Sichtbarkeit mit echten Kundenkonten prüfen.
- [ ] [Entwickler-Werkzeugkasten](docs/development/developer-toolkit.md): neutraler Import und Export,
  Testdaten.
- [ ] Zugriff aus der Ferne mit eigenem Anmelde- und Freigabekonzept.
- [ ] Clientseitige Übertragung rein numerischer Assetnummern als Text untersuchen.
- [ ] Teambezogene Einschränkung und weitere lesende Bereiche nach Bedarf.

**Verbreitung**

- [ ] Veröffentlichungsweg im Claude Directory prüfen. Laut
  [Anleitung](https://claude.com/docs/directory/publish) (Stand 01.12.2026) werden Desktop-Pakete nicht mehr
  direkt angenommen, sondern Plugin-Bundles.
- [ ] Rückmeldungen von Anwendern sammeln und daraus Verbesserungen ableiten.

## Arbeitsweise

- Vor jeder neuen Funktion die echten Felder und Rechte an einem Testsystem ansehen.
- Live-Schreibtests gehören zu jedem Schritt; jede Änderung gibt der Betreiber frei.
- Ein Release je fertiger Funktion.
- Verpackung und Diagnose nur, wenn sie einen Schritt oben blockieren.
