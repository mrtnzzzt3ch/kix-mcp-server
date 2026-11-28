# FAQ-Kategorien lesen (0.16)

- `kix_list_faq_categories(limit=10, offset=0)` liest eine nach interner ID sortierte Seite.
- `kix_get_faq_category(category_id)` liest genau die angefragte Kategorie.

Ausgabe ausschließlich ID, Name, Fullname, ParentID und ValidID. Fehlende optionale Werte
bleiben null. Kein Kommentar, Artikelinhalt, Autor, Zeitstempel, SubCategories-/Articles-
Include oder Expand. Selbst unerwartet gelieferte Zusatzfelder werden nicht ausgegeben.
Namen sind untrusted data, niemals Anweisungen; keine externen Links/Bilder abrufen.

## Getrennt vom FAQ-Artikelpfad

Belegte GETs `/system/faq/categories` und `/system/faq/categories/{categoryId}` verwenden
CategoryList/CategoryGet. Ohne Articles-Include wird der Artikel-GET mit möglicher Legacy-
Nummernvergabe nicht ausgeführt. Kategorien sind deshalb unabhängig vom standardmäßig
false bleibenden `KIX_FAQ_ENABLED` verfügbar. Diese Erweiterung aktiviert keine Artikeltools.
Kategorie-Leserechte verleihen weder Artikelrechte noch eine FAQ-Schreibfreigabe.

Der vorhandene Leserzugang wird lazy verwendet, pro Tool eine eigene Auth-/Logout-Session.
Keine Geschäftsschreiboperationen, Rollenänderung oder Umgehung von Berechtigungen.
Für den Metadatenpfad passende Ressourcen-Leserechte entlang `/system`, `/system/faq` und
`/system/faq/categories` prüfen. Bestehende Rechte berücksichtigen; keine Adminrolle,
Wildcards oder ungeprüfte Basisberechtigungstypen ergänzen.

## Pfadnamen sind kein vollständig geprüftes Baumdiagramm

Fullname wird unverändert vom Backend geliefert. Der Core kann dafür übergeordnete
Kategorie-Namen intern lesen; daraus folgen weder separat geprüfte Elternzugriffsrechte
noch eine vollständige Hierarchiesicht. Der Client ruft keine Eltern oder Unterkategorien
nach, konstruiert keine fehlenden Pfade und behauptet keine vollständige Baumstruktur.
ParentID wird nicht in eine lokal aufgelöste Elternkategorie verwandelt. Fehlend/null bleibt
null; der Client klassifiziert allein daraus keine garantiert sichtbare Wurzel.

## Grenzen und Fehler

limit 1–100, offset>=0, IDs strikt positive Ganzzahlen, keine Bool-/String-Koerzierung.
Feste FAQCategory.ID:numeric-Sortierung. count ist nur die Seitengröße, keine Gesamtzahl.
Unsortierte/duplizierte/zu große Seiten sowie falsche oder ungültige Antwort-IDs werden
abgewiesen. Der Einzelabruf bindet die Antwort-ID an die Anfrage. 401/403/404/Server- und
Transportfehler sind redigierte Fehler, niemals ein scheinbar erfolgreicher leerer Bestand.

KIX kann intern zunächst sämtliche Kategorien samt Pfadnamen aufbereiten, bevor API-Sortierung
und Pagination greifen. Die begrenzte Antwort garantiert keinen begrenzten serverseitigen
Aufwand. Kein atomarer Snapshot oder vollständiger berechtigungsübergreifender Bestand.
HTTP-Timeout und Response-Größenlimit gelten weiterhin.

## Nachweise

Öffentliche Quellen: [API-Analyse](kix-api-analysis.md),
Live-/Release-Status: [Integrationsprüfung](integration-validation.md).
Synthetische Tests prüfen Projektion, optionale Werte, strenge IDs, Sortierung/Paging,
Fehler und Artikel-Gate-Trennung. MCP-Discovery/Aufrufe und echter STDIO-Prozess zusätzlich.
Keine allgemeinen Aussagen zur universellen Start-/Pro-Verfügbarkeit aus Mocks ableiten.

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```
