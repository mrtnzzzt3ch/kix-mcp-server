# FAQ / Wissensdatenbank

## Kategorien

`kix_list_faq_categories` und `kix_get_faq_category` gehen sofort. Sie liefern Name, Pfad und
übergeordnete ID, aber keine Artikel.

## Artikel

| Werkzeug | Liefert |
| --- | --- |
| `kix_list_faq_articles` | Titel und Nummern |
| `kix_search_faq_articles` | Treffer nach Titel, exakter Nummer oder Kategorie; keine Volltextsuche |
| `kix_get_faq_article` | Text der ersten drei Inhaltsfelder, höchstens 20.000 Zeichen |

Im Desktop-Paket sind Artikel gesperrt. Ohne Paket sind sie ausgeschaltet, aus einem Grund:

> **Das bloße Lesen kann in KIX etwas ändern.** Fehlt einem alten Artikel die Nummer, ergänzt KIX sie beim
> Abruf, auch bei Listen und Suchen.

### Vor dem Einschalten prüfen

Auf dem KIX-Server ausführen. `KIX_DB_CONTAINER` vorher auf den Namen des Datenbank-Containers setzen. Die
Abfrage ändert nichts:

```sh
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

Nur bei `articles_with_legacy_number_risk` = 0 einschalten. Danach in der
[Lesekonfiguration](native-installation.md) `KIX_FAQ_ENABLED=true` setzen und dem Lesekonto READ auf `/faq`
und `/faq/articles` geben. Die Prüfung ist eine Momentaufnahme.

Ein lesbarer Artikel ist nicht automatisch für Kunden freigegeben; achte auf `customer_visible`. Artikelinhalte
wurden noch nicht mit einem echten KIX geprüft.
