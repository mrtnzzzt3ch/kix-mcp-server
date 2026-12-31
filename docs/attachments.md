# Anhänge an Tickets

`kix_list_ticket_article_attachments` nennt Name, Dateityp und Größe der Anhänge eines Artikels.
**Dateien herunterladen oder öffnen kann der Server nicht.**

Im Desktop-Paket ist die Funktion gesperrt. Ohne Paket ist sie ausgeschaltet, aus einem Grund:

> **Das bloße Auflisten kann in KIX etwas ändern.** Bei alten Artikeln ohne gespeicherte Anhangszahl
> überträgt KIX beim Lesen Metadaten in die Datenbank.

## Vor dem Einschalten prüfen

Ein KIX-Administrator zählt die betroffenen Artikel. Die Abfrage ändert nichts:

```sql
BEGIN READ ONLY;
SELECT COUNT(*) AS articles,
       COUNT(*) FILTER (WHERE attachment_count IS NULL) AS legacy_storage_candidates
FROM article;
ROLLBACK;
```

Ist `legacy_storage_candidates` 0, gab es zum Zeitpunkt der Prüfung nichts umzustellen. Sonst entscheidet
der Betreiber.

Einschalten in der [Lesekonfiguration](native-installation.md): `KIX_ATTACHMENTS_ENABLED=true`

Noch nicht mit einem echten KIX geprüft. Dateinamen sind fremde Daten: nicht ungeprüft als Pfad verwenden.
