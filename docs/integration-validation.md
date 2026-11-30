# Integrationsprüfung

Öffentliche Fassung: konkrete Betreiberchroniken, Rollen-/Objektkennungen,
Zeitstempel und interne Infrastrukturangaben wurden entfernt, auch aus der
veröffentlichten Git-Historie. Private Originalnachweise werden nicht mitgeliefert.

## Aussagegrenzen

Automatisierte Prüfungen verwenden synthetische Daten und lokale HTTP-Mocks.
Discovery und echte STDIO-Starts prüfen die Client-/Paketgrenzen. Solche Prüfungen
beweisen keine universellen KIX-Rechte, Editionskompatibilität oder Nebenwirkungsfreiheit.
Begrenzte frühere Betreiberpiloten sind kein reproduzierbarer öffentlicher Live-Nachweis.

Aktuelle Test-/Build-Ergebnisse und verbleibende Veröffentlichungsgrenzen stehen
im Veröffentlichungsbericht, sofern dieser im jeweiligen Versionsstand vorhanden ist.
API-Verträge und öffentliche Quellen bleiben in kix-api-analysis.md dokumentiert.

## Bereinigter Patch 0.30.2

Lokale Wiederholungsprüfung nach der Historienbereinigung: locked Sync, Ruff check/format,
1.356 Tests mit 100% Statement-/Branch-Coverage, Core-/Beispiel-Build und Lizenz-/
Distributionsgrenzen erfolgreich. MCPB mit gepinntem offiziellem Schema und echtem
isoliertem STDIO-Start geprüft; kein KIX-Aufruf. Zwei bekannte Authlib-Abkündigungswarnungen.

Der geprüfte lokale MCPB-Hash lautet
`58d99ff9e63955fa6f68221b83f1c3147a6aefb64cdb8fe23934b19379fbbe27`.
Remote-Bereinigung, neue CI und Release werden getrennt nachgetragen.
