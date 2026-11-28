-- Aggregate operator preflight only; never repair or migrate application data.
BEGIN READ ONLY;

SELECT
    (SELECT COUNT(*) FROM faq_item) AS faq_articles,
    (SELECT COUNT(*) FROM faq_item
     WHERE f_number IS NULL OR f_number IN ('', '0')) AS faq_legacy_number_candidates,
    (SELECT COUNT(*) FROM article) AS ticket_articles,
    (SELECT COUNT(*) FROM article
     WHERE attachment_count IS NULL) AS attachment_legacy_storage_candidates;

ROLLBACK;
