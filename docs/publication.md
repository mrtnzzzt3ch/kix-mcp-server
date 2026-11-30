# Veröffentlichungsvorbereitung

Das Repository bleibt privat. Apache-2.0 ist für den eigenen Projektcode gewählt;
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
keine vollständige GitHub-Bereinigung bestätigt und das Repository bleibt privat.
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
