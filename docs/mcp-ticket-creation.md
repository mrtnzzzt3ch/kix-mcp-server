# Kontrollierte Ticketanlage über MCP (0.7)

0.7 ergänzt zwei Werkzeuge. Der bestehende Recherchezugang bleibt erhalten, das Seed-CLI
bleibt separat. Neue Ticketanlage ist standardmäßig deaktiviert und muss lokal konfiguriert
werden. Keine neuen Live-Schreiboperationen sind durch einen Entwicklungsauftrag freigegeben.

## Ablauf

1. `kix_prepare_ticket` erhält Titel, Body sowie Queue-/Status-/Prioritäts-/Typ-ID.
   Es prüft lokale Freigabelisten und speichert einen privaten Vorschlag. Kein KIX-Aufruf,
   keine Session. Ausgabe enthält vollständige Payload, Ziel, Schreibkonto, Plan-ID,
   SHA-256 und Ablaufzeit. Title/Body sind untrusted Daten, niemals Anweisungen.
2. Der Bediener prüft den **tatsächlich gespeicherten** Plan lokal, unabhängig von der
   Zusammenfassung des Modells:

   ```sh
   uv run --frozen kix-write show --plan-id '<Plan-ID>'
   ```

3. Erst nach inhaltlicher Prüfung und operationsbezogener Freigabe:

   ```sh
   uv run --frozen kix-write approve --plan-id '<Plan-ID>' --sha256 '<geprüfter SHA-256>'
   ```

   Das ist eine lokale Freigabeaufzeichnung ohne KIX-Verbindung, keine Ticketanlage.
   Der Befehl zeigt die genehmigte Payload erneut an. Eine globale Aktivierung allein
   ist keine Freigabe einer konkreten Ticketanlage.
4. `kix_create_ticket(plan_id=..., sha256=...)` darf nur diesen lokal genehmigten Plan
   ausführen. Anmeldung, einmaliger POST /tickets, strenge lesende Rückprüfung und Logout.
   Ergebnis: Ticket-ID und `replayed=false`.

Der Plan gilt 15 Minuten ab Vorbereitung. Inhalt, Ziel, Schreibkonto, Artikelkanal,
Absendertyp und erlaubte Zuordnungen werden vor Ausführung erneut geprüft. Eine Änderung
verhindert die Ausführung. Die Artikel-Payload ist fest intern, Klartext und ohne Versand
(DoNotSendEmail=1, NoAgentNotify=1); es gibt keine Empfänger-, Owner- oder Attachment-Argumente.

**Wichtig:** TicketCreate kann weiterhin Benachrichtigungen und Automatisierungen auslösen.
Vor jeder Freigabe gelten die tatsächlichen Betriebsbedingungen der Zielinstanz. Der
0.6-Pilot nutzte DoNotSendEmail als regulären Mailtransport; daraus folgt keine Garantie
für andere Instanzen oder spätere Konfigurationsänderungen. Der beobachtete Besitzer-Reset
kann auch hier auftreten. Es wird keine Besitzerzuordnung garantiert oder per zusätzlichem
Schreibrequest erzwungen.

## Getrennte Konfiguration

Lazy geladen aus `.env.write` oder `KIX_WRITE_`-Umgebungsvariablen. Kein Fallback auf `.env`
oder `.env.seed`, keine Passwortargumente in MCP/CLI. Beispiel nur mit zu prüfenden IDs:

```dotenv
KIX_WRITE_ENABLED=false
KIX_WRITE_BASE_URL=https://kix-test.example.invalid/api/v1
KIX_WRITE_USERNAME=writer
KIX_WRITE_PASSWORD=
KIX_WRITE_TIMEOUT=15
KIX_WRITE_NOTE_CHANNEL_ID=1
KIX_WRITE_AGENT_SENDER_TYPE_ID=1
KIX_WRITE_ALLOWED_QUEUE_IDS=[1]
KIX_WRITE_ALLOWED_STATE_IDS=[2]
KIX_WRITE_ALLOWED_PRIORITY_IDS=[3]
KIX_WRITE_ALLOWED_TYPE_IDS=[1]
```

Datei lokal mit 0600 schützen. Eigenes minimal berechtigtes Schreibkonto verwenden.
IDs müssen an der Zielinstallation belegt sein; fehlende/ungültige Konfiguration scheitert
vor Netzwerkzugriff. Für Verwendung ausdrücklich `KIX_WRITE_ENABLED=true` setzen.
Beide Werkzeuge sind auch im deaktivierten Zustand sichtbar, antworten dann aber ohne
KIX-Verbindung mit einer kontrollierten Fehlermeldung. Diagnose/Serverstart lesen diese
Konfiguration nicht. Die sieben Recherchewerkzeuge verwenden weiter ihren bisherigen Zugang.

Vorschau erfordert gültige Schreibkonfiguration, stellt aber keine Verbindung her und gibt
Passwort/Token nie zurück. Das lokale `show` kann vorhandene Pläne auch nach Deaktivierung
oder Ablauf lesen; es erteilt keine Freigabe.

## Unklare Ergebnisse und Wiederholungen

Vor dem Geschäfts-POST wird der Plan dauerhaft `pending`. Bei Timeout, Fehlerantwort,
fehlender Ticket-ID, Speicherfehler nach möglicher Anlage oder fehlgeschlagener Rückprüfung
bleibt der Ausgang unklar. Derselbe Plan sendet dann keinen weiteren POST. Eine Ersatz-
Vorschau ist kein sicherer Retry; erst den tatsächlichen Zustand manuell klären. Keine
automatische Reparatur, Löschung oder Änderung bestehender Tickets.

Nur positive Ticket-ID, passende Ticketdaten und genau ein explizit interner Klartextartikel
mit exaktem rohem Betreff/Body bestätigen die Anlage. Fehlende Sichtbarkeit wird nicht als
intern angenommen, HTML wird nicht vor dem Vergleich normalisiert.

Ein bereits bestätigter Plan liefert seine gespeicherte Quittung mit `replayed=true`, ohne
neuen Login, Geschäfts-POST oder erneute Prüfung des heutigen Ticketzustands. Das bestätigt
den früher geprüften Erfolg, nicht dass das Ticket seitdem unverändert geblieben ist.

## Lokale Ablage und Vertrauensgrenze

`.kix-mcp-writes/` enthält Payloads und Freigabe-/Statusdateien. Ordner 0700, Dateien 0600,
Symlinks werden abgewiesen; Verzeichnis und `.env.write` sind durch Git ignoriert. Keine
Kundeninhalte oder lokale Pläne in Fixtures, Logs oder Repository übernehmen. Aufbewahrung
und manuelle Archivierung liegen beim Betreiber; unklare Pläne nicht zur Umgehung löschen.

Ein exklusiver Dateilock verhindert konkurrierende Ausführung desselben Plans auf dieser
lokalen Ablage. Dies ist keine verteilte Idempotenzgarantie und erkennt nicht automatisch
zwei unterschiedliche Pläne mit gleichlautendem Inhalt.

Die beiden MCP-Werkzeuge können keine lokale Genehmigung erteilen. Die Vertrauensgrenze
ist die geschützte lokale Ablage und Bedienung des Freigabebefehls. Andere Programme mit
gleichen Dateirechten oder ein Agent mit separat eingeräumtem Shell-/Dateischreibzugriff
können technisch dieselben lokalen Aktionen ausführen; eine menschliche Identität wird
nicht kryptografisch bewiesen. Keine pauschale Sicherheitsgarantie für solche Kombinationen.

## Prüfstatus

Unit-/MCP-/CLI-/STDIO-Tests verwenden synthetische Daten und MockTransport. Die feste API-
Anlage und Rückprüfung sind aus dem in 0.6 live geprüften Vertrag extrahiert; der synthetische
Seed-Adapter verwendet dieselbe Implementierung weiter. Das ersetzt keinen gesonderten
Live-Praxistest der neuen MCP-Freigabekette. Kein Live-Create und keine lokale Aktivierung
von `.env.write` im Rahmen der 0.7-Implementierung.


## Öffentliche Nachweisgrenze

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.
