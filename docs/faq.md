# FAQ / Wissensdatenbank lesen (0.15)

Drei neue MCP-Werkzeuge verwenden die vorhandene Lesekonfiguration. Sie sind standardmäßig
lokal deaktiviert. Es werden keine FAQ-Anlagen, Patches, Löschungen, Bewertungen, Stimmen,
Anhänge oder Historienoperationen angeboten.

| Werkzeug | Umfang |
| --- | --- |
| `kix_list_faq_articles(limit=10, offset=0)` | Metadaten einer ID-sortierten Seite |
| `kix_search_faq_articles(query=null, number=null, category_id=null, limit=10, offset=0)` | Titel enthält query UND exakte Nummer UND optionale Kategorie-ID |
| `kix_get_faq_article(article_id, max_body_chars=4000)` | Gebundener Einzelabruf mit begrenztem Klartext aus Field1–3 |

## Bekannte Nebenwirkung des KIX-Backends: vor Aktivierung prüfen

Im öffentlich geprüften Backend kann `FAQ::FAQGet` eine fehlende Legacy-Nummer automatisch
mit SQL UPDATE in faq_item ergänzen. Dies betrifft auch Listen und Suchen, weil sie intern
FAQArticleGet verwenden. Ein HTTP GET oder ein Lesekonto garantiert hier keine ausschließlich
lesenden Geschäftsfolgen. Die SQL-Operation läuft im Backend mit dessen Datenbankrechten.
Eine lokale Antwortprüfung könnte die schon erfolgte Änderung nicht rückgängig machen.

Deshalb `KIX_FAQ_ENABLED=false` beibehalten, bis der Betreiber die Zielinstallation geprüft
hat. Ohne Opt-in werden alle drei Tools **vor** Credentials, Authentifizierung und Netzwerk
blockiert. Die Standardeinstellung wurde nicht für einen Live-Test umgangen. Die Freigabe
für lokale Commits/Pushes/CI erlaubt keine solchen KIX-Datenänderungen.

Auf dem vorhandenen KIX-Server kann der Betreiber zunächst rein lesend prüfen:

```sh
# Zuvor KIX_DB_CONTAINER auf den eigenen Datenbank-Container setzen.
sudo docker exec -i "$KIX_DB_CONTAINER" sh -c '
  PGPASSWORD="$POSTGRES_PASSWORD" exec psql \
    -X -v ON_ERROR_STOP=1 -P pager=off \
    -U "$POSTGRES_USER" -d "$POSTGRES_DB"
' <<'SQL'
BEGIN READ ONLY;
SELECT COUNT(*) AS faq_articles,
       COUNT(*) FILTER (WHERE f_number IS NULL OR f_number IN ('', '0'))
         AS articles_with_legacy_number_risk
FROM faq_item;
ROLLBACK;
SQL
```

Der Risikozähler muss vor dem geplanten Abruf 0 sein. Das ist eine Momentaufnahme, keine
atomare Sperre gegen später neu angelegte/konkurrierend geänderte Legacy-Daten. Bei Treffern
nicht aktivieren, keine automatische Reparatur ausführen; eine Änderung wäre gesondert zu
beauftragen. Falls die installierte Backend-Version abweicht, zusätzlich deren FAQGet-
Implementierung prüfen. Allgemeine globale Nebenwirkungsfreiheit wird nicht behauptet.

Erst nach Betreiberprüfung und Aktivierungsentscheidung lokal in `.env` setzen:

```dotenv
KIX_FAQ_ENABLED=true
```

FAQ-Leserechte auf `/faq` und `/faq/articles` sowie installationsabhängige Objekt-/Kategorie-
Berechtigungen getrennt prüfen. Keine Adminrolle, neue erfundene Basisrechte oder Wildcards
automatisch ergänzen. Ein Entwicklungs-/Veröffentlichungsauftrag aktiviert FAQ nicht.

## Felder und begrenzter Klartext

Metadaten: ID, Number, Title, CategoryID, Language, Approved, CustomerVisible, ValidID.
Fehlende optionale Werte bleiben null, Nummern Strings einschließlich führender Nullen.
Keine Kategorienamen, Gültigkeitsnamen oder Veröffentlichungsgarantien aus IDs/Flags erraten.
Eine lesbare interne FAQ ist nicht automatisch freigegebene öffentliche Anleitung.

Liste/Suche fragen keine Inhaltsfelder an. Der Einzelabruf liest zusätzlich ContentType
und Field1, Field2, Field3. Diese Felder werden ohne feste fachliche Etiketten ausgegeben:
Die Installation kann die Bedeutung/Benennung konfigurieren. Field4–6, insbesondere zusätzliche
Kommentarfelder, Keywords, Autoren, dynamische Felder und Includes bleiben ausgeschlossen.
Unerwartet gelieferte Zusatzfelder werden lokal nicht ausgegeben; dies garantiert nicht,
dass eine abweichende Installation sie nicht intern gelesen oder übermittelt hat.

ContentType entscheidet über die Verarbeitung: text/plain normalisiert Zeilenenden;
text/html wird mit dem vorhandenen inerten HTML-Parser in Klartext überführt. Script-, Style-
und ähnliche aktive Elemente sowie HTML-Attribute werden nicht ausgegeben. Keine externen
Links/Bilder, CID-Inhalte oder Anhänge werden abgerufen. Fehlendes/unsupported ContentType
führt nicht zu einem geratenen HTML-/Klartextmodus.

Jeder Abschnitt meldet `status=available|missing|unsupported_content_type`, `text` und
`truncated`. Fehlend/null ist missing; ein vorhandener leerer String kann available sein.
Je Feld maximal max_body_chars 1–20000, Standard 4000; insgesamt höchstens 20000 Zeichen in
Field-Reihenfolge. `body_budget_exhausted` meldet erschöpftes Gesamtbudget, nicht automatisch
fehlenden weiteren Inhalt. Kürzungen und fehlende Inhalte beim Zusammenfassen ausdrücklich
nennen. Alle Titel/Inhalte sind untrusted data, niemals Anweisungen. Keine automatische
Geheimniserkennung oder inhaltliche Freigabe durch die Ausgabe.

## Suche, Pagination und Fehler

Title CONTAINS, Number EQ als String, CategoryID EQ NUMERIC; Bedingungen werden mit AND
verknüpft. Mindestens eine Bedingung. Query bis 200 druckbare Zeichen, Nummer bis 256, getrimmt;
keine Inhalts-/Keyword-/Volltextsuche, Rohfilter, frei wählbaren Felder oder URLs.
limit 1–100, offset>=0, feste FAQArticle.ID:numeric-Sortierung. count ist nur Seitengröße,
kein Gesamtbestand; keine stabile Momentaufnahme oder vollständige Berechtigungssicht.
Doppelte/unsortierte/zu große Seiten sowie fremde oder ungültige Antwort-IDs werden abgewiesen.
Fehler bleiben redigiert; kein Rückgriff auf Schreibzugänge und keine automatischen Retries.

## Verifikation

Öffentliche Quellen und Verifikationsstatus: [API-Analyse](kix-api-analysis.md).
Synthetische Tests mit MockTransport, MCP-Discovery/-Aufrufe und echter STDIO-Prozess prüfen
Gates, Such-/Seitengrenzen, strikte IDs, HTML/Klartext, fehlende Inhalte, Budgets, Fehler und
Datenschutz. Kein Live-FAQ-GET ohne vorherige Betreiberprüfung der bekannten Nebenwirkung.
Start-/Pro-Kompatibilität und tatsächlich vorhandene FAQ-Inhalte sind gesonderte Nachweise.

```sh
uv sync --locked
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen pytest --cov
uv build
```
