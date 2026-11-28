# Ticketartikel: Anhangsmetadaten 0.19

`kix_list_ticket_article_attachments(ticket_id, article_id, limit=10, offset=0)`
liefert ausschließlich Anhangs-ID, Dateiname, Content-Type und Größe in Bytes.
IDs müssen positive Integers sein; limit 1–100 und offset >= 0. Sortierung nach
numerischer Anhangs-ID. `count` zählt diese Seite, keine Gesamtzahl oder Momentaufnahme.
Fehlende optionale Werte bleiben null. Dateinamen sind fremde Daten, keine sicheren Pfade.

## Aktivierung und bekannte GET-Nebenwirkung

Standardmäßig `KIX_ATTACHMENTS_ENABLED=false`. Die Prüfung erfolgt vor Lesekonfiguration,
Auth und Netzwerk sowie erneut in der Client-Methode vor dem GET. Ein direkter interner
Clientaufruf kann bereits eine Session geöffnet haben, führt bei deaktiviertem Schalter
aber keinen Anhangs-GET aus. Der Schalter ist unabhängig von FAQ-/Schreibschaltern; kein Fallback
auf den Schreibzugang und keine automatische Rechteänderung.

Belegter Backend-Code ruft vor Metadatenzugriff `_CheckAndSwitchArticleAttachmentMeta` auf.
Bei `article.attachment_count IS NULL` kann er alte Dateisystem-Metadaten nach
`article_attachment` übernehmen und `article.attachment_count` aktualisieren. Das gilt
auch ohne Content-Include. Eine Entwicklung/Veröffentlichung erlaubt diesen Live-Effekt nicht.

Vor einer Aktivierungsentscheidung kann der Betreiber rein lesend prüfen:

```sql
BEGIN READ ONLY;
SELECT COUNT(*) AS articles,
       COUNT(*) FILTER (WHERE attachment_count IS NULL) AS legacy_storage_candidates
FROM article;
ROLLBACK;
```

Das ist eine Momentaufnahme und kein atomarer Nachweis zukünftiger Schreibfreiheit.
Kein automatisches Reparieren oder Migrieren, kein erfundener NoWrite-Parameter.
Bis zur gesonderten Entscheidung keine Live-Anhangs-GETs; ein lokaler Test des
deaktivierten Tools benötigt keine Instanzverbindung.

## Grenzen

Ein fester GET auf `/tickets/{ticketId}/articles/{articleId}/attachments`, keine Includes,
Expands, ZIP-/Einzeldatei-/Content-Abfragen oder Inline-Optionen. KIX prüft serverseitig,
ob der Artikel zum Ticket gehört; die Liste enthält selbst keine Eltern-IDs, deshalb
keine Behauptung eines unabhängigen clientseitigen Elternnachweises. Fehler brechen ab.

Objektqualifizierte Feldauswahl `Attachment.ID,Attachment.Filename,Attachment.ContentType,Attachment.FilesizeRaw`.
`Content`, `ContentToken`, Content-ID und weitere Felder werden auch bei unerwarteter
Mitlieferung lokal verworfen. Keine Downloads, URL-/Dateisystemzugriffe oder externe Bilder.
Der Backend-Code verwendet ohne Content-Include `NoContent`; die API erzeugt dennoch
einen Token und bereitet die Liste vor Paging vor. Die Seitengrenze begrenzt weder alle
internen KIX-Arbeiten noch beweist sie vollständige Objekt-/Basisrechte.

Transport: TLS, Timeouts, 2-MiB-Antwortgrenze, eigene kurzlebige Lesesession wie bisher.
Tests ausschließlich synthetisch; positiver Live-Anhang und Live-Paging noch ungeprüft.
