# Veröffentlichungsvorbereitung

Das neue Repository ist seit dem 30.11.2026 öffentlich. Apache-2.0 ist für den eigenen Projektcode gewählt;
Abhängigkeiten und KIX behalten ihre eigenen Lizenzen.

## Beauftragte Bereinigung

Vor Public werden persönliche Commit-/Tag-Identitäten und konkrete Betreiberchroniken
auch in den erreichbaren historischen Branches/Tags anonymisiert. Die öffentliche
Projektidentität ist bewusst generisch; sie bezeichnet keine erreichbare Kontaktadresse.
Synthetische Beispiele und öffentliche technische API-Verträge bleiben erhalten.

Eine ignorierte private Sicherung dient ausschließlich der lokalen Wiederherstellung und
wird nicht veröffentlicht. Alte CI-Läufe/Artefakte und Release-Dateien müssen entfernt
werden, soweit sie vorherige Datenkopien oder Commit-Metadaten enthalten. Der neue Release
wird aus dem bereinigten Stand gebaut. Frühere Commit-/CI-Links sind nach der Bereinigung
kein verlässlicher öffentlicher Nachweis mehr.

## Grenzen

Ein Secret-Scan ist keine Garantie. Eine saubere erreichbare Historie beweist zudem nicht,
dass GitHub alte Commitansichten oder nicht mehr referenzierte Objekte entfernt hat.
Alte Hashes werden gesondert geprüft. Solange relevante Altansichten abrufbar sind, ist
keine vollständige GitHub-Bereinigung bestätigt und das betroffene alte Repository bleibt privat.
GitHub beschreibt diese Grenze unter
[Entfernung sensibler Daten](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Abschluss vor öffentlicher Sichtbarkeit

1. Alle erreichbaren Texte, Commit-/Tag-Identitäten und einen frischen Remote-Klon prüfen.
2. Tests, Ruff, Builds, Lizenz-/Distributionsgrenzen und echte MCPB-STDIO-Prüfung ausführen.
3. Bereinigte Refs übertragen, alte Downloads/CI-Kopien entfernen, neuen Release prüfen.
4. Verbleibende GitHub-Altansichten klären; keine öffentliche Umschaltung allein aufgrund
   grüner Tests oder eines erfolgten Force-Pushs behaupten.
5. Nach gesonderter Public-Entscheidung private Sicherheitsmeldungen aktivieren und
   README, Lizenz und Downloads ohne Anmeldung prüfen.

## Lokaler Nachweis

62 historische Commits in einem isolierten Mirror anonymisiert; 32 lokale Branches und
30 Tags berücksichtigt. Alle 1.201 erreichbaren Objekte auf die festgelegten privaten
Kennungen und Autoren-/Committer-/Tagger-Identitäten geprüft: kein Befund. Zusätzlicher
Gitleaks-Lauf ohne erkannten Secret-Befund. Das ist eine Prüfung der festgelegten Muster,
keine automatische Erkennung jeder denkbaren persönlichen Information.

Ein unabhängiges Review bestätigt den Erhalt aller 77 verschiedenen öffentlichen
Upstream-Quellenlinks der API-Analyse. Konkrete Betreiberchroniken werden nicht publiziert.
Synthetische Beispiele sind keine für eine Zielinstallation bestätigten Konten oder IDs.

## Durchgeführte Remote-Bereinigung

Die veröffentlichten Branch-/Tag-Refs wurden mit exakten Altstand-Leases atomar ersetzt.
Ein anschließend frisch von GitHub geklonter Mirror enthält keine der geprüften privaten
Kennungen und ausschließlich die neutrale Commit-/Tag-Identität. Alle 31 zuvor vorhandenen
Remote-Refs stimmen mit den bereinigten lokalen Refs überein.

91 alte Actions-Läufe, 22 alte Artefakte und fünf alte Releases wurden entfernt. Neue
Prüfläufe und das bereinigte Paket bleiben davon getrennt. Frühere Tag-Namen verweisen
jetzt auf bereinigte Quellstände; alte Commit-IDs und Binärdownloads sind nicht weiterzuverwenden.
Andere alte Klone dürfen die entfernte Historie nicht erneut zurückpushen.

## Umzug am 30.11.2026

GitHub Support hat eine Entfernung der historischen persönlichen Angaben abgelehnt:
Der Anbieter bewertet sie nicht als sensible Datenexposition. Eine Löschung alter
Serverobjekte ist daher nicht bestätigt. Das bisherige Repository bleibt unter einem
Archivnamen privat; es wurde nicht gelöscht.

Mit ausdrücklicher Zustimmung des Inhabers wurde ein neues, unabhängiges Repository
unter der bisherigen Projektadresse erstellt, kein Fork. Aus einem frischen Netzwerkklon
wurden ausschließlich der bereinigte main und 31 bereinigte Tags übertragen. Die Prüfung
aller 1.246 erreichbaren Objekte ergab keine Treffer für die festgelegten privaten Muster.
Alle 61 ursprünglichen Commitobjekte fehlen in diesem Klon. Drei API-Stichproben im neuen
Repository antworteten mit „No commit found“ (HTTP 422). Dies ist keine Aussage über
Kopien in fremden Klonen oder die Entfernung im alten privaten Repository.

Release v0.30.2 wurde mit unveränderten geprüften Dateien neu bereitgestellt.
MCPB-SHA-256: `58d99ff9e63955fa6f68221b83f1c3147a6aefb64cdb8fe23934b19379fbbe27`.
Die neuen [main-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/46439523551)
und [Tag-CI](https://github.com/mrtnzzzt3ch/kix-mcp-server/actions/runs/46439523759)
sind auf Ubuntu/macOS erfolgreich. Private Sicherheitsmeldungen sind aktiviert. Frühere Actions-Laufnummern gehören zum privaten Vorgänger und sind
keine Lauf-Links des neuen Repositorys.

Nach der Umschaltung ohne Anmeldung geprüft: Projektseite, README, Apache-Lizenz,
Release und Sicherheitsseite jeweils HTTP 200. Der öffentliche MCPB-Download stimmt
mit dem oben genannten SHA-256 überein. Die Sicherheitsseite verlinkt private Meldungen;
die API meldet `enabled: true`. Es wurde keine Testmeldung versendet.

Ein anschließend anonym geklonter öffentlicher Stand enthält 1.253 erreichbare Objekte
ohne Treffer für die festgelegten Muster; alle 61 ursprünglichen Commitobjekte fehlen.
Die drei alten Commit-Webadressen sowie das private Archiv antworten anonym mit HTTP 404.
