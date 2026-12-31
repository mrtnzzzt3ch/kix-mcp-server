# Verbindung prüfen

```text
Prüfe die Verbindung zu KIX.
```

Claude ruft `kix_check_connection` auf. Es meldet sich an, fragt fünf Bereiche kurz ab und meldet sich ab.
Inhalte gibt es dabei nicht aus. (`server_info` prüft nur, ob das Programm läuft, nicht KIX.)

## Gesamtergebnis

| Status | Bedeutung | Nächster Schritt |
| --- | --- | --- |
| `ok` | alle fünf Bereiche antworten | los geht's |
| `partial` | mindestens ein Bereich nicht, vielleicht alle | Tabelle unten |
| `configuration_invalid` | Adresse, Konto oder Passwort fehlt oder ist ungültig | Eingaben prüfen; die Adresse endet auf `/api/v1` |
| `connection_failed` | Anmeldung oder Netzwerk scheitert | Adresse, Passwort, VPN, Zertifikat prüfen |
| `authentication_failed` | die Anmeldung wurde unterwegs ungültig | noch einmal versuchen |

## Einzelne Bereiche

| Status | Bedeutung |
| --- | --- |
| `endpoint_ok` | antwortet; leer ist auch in Ordnung |
| `forbidden` | gesperrt: [fehlendes Recht](kix-account-setup.md#wenn-etwas-nicht-geht) oder ein Proxy vor KIX |
| `not_available` | nicht gefunden oder nicht sichtbar |
| `authentication_failed` | Anmeldung wurde abgelehnt oder ungültig |
| `invalid_response` | angemeldet, aber die Antwort hat nicht die erwartete Form |
| `error` | anderer Fehler |
| `deadline_exceeded`, `not_checked` | Zeit abgelaufen oder nicht mehr geprüft |

**Kommt „forbidden“ überall oder scheitert die Anmeldung mit „HTTP 403 with HTML“**, blockiert oft ein Proxy
oder eine Firewall. Prüfe dort, welche Rechner zugelassen sind, bevor du Rechte in KIX
erweiterst.

**Ein `ok` heißt nicht, dass alles erlaubt ist.** Einzelne Tickets, Asset-Klassen oder das Schreiben können
trotzdem gesperrt sein. FAQ-Artikel, Anhänge und Verknüpfungen werden nicht geprüft.

Ohne Desktop-Paket prüfst du auch im Terminal:
[check-setup](native-installation.md#4-prüfen).
