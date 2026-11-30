# Erste öffentliche Veröffentlichung

Stand: 30.11.2026. Arbeitgeberfreigabe und Lizenzwahl Apache-2.0 wurden vom Projektinhaber
mitgeteilt. Das ist keine unabhängige rechtliche Prüfung. Das Repository bleibt während
der Vorbereitung privat; eine Änderung der Sichtbarkeit wird gesondert ausgeführt.

## Prüfung vor der Sichtbarkeitsänderung

Geprüfte Ausgangsbasis: `historical-commit`.

- Alle 58 von lokalen Branches und Tags erreichbaren Commits wurden mit Gitleaks 8.30.1
  und vollständiger Redigierung geprüft: keine erkannten Secrets.
- Zusätzlich heruntergeladen: 12 Dateien aus vier GitHub-Releases, 18 Actions-Artefakte
  und Protokolle aller 87 erfassten CI-Läufe. Alle 117 Downloads waren verfügbar.
- Archive einschließlich MCPB und darin enthaltener Wheels wurden begrenzt rekursiv
  entpackt: zusammen mit dem getrackten Stand 4.288 Dateien, ca. 32,4 MB unkomprimiert.
  Ein weiterer Gitleaks-Lauf sowie die erfassten Release-/Actions-Metadaten ergaben keine
  erkannten Secrets. Private lokale Konfigurationen wurden nicht mit eingepackt.
- Der Scanner ist keine Garantie: unbekannte Formate, verschleierte Secrets, nicht
  erreichbare Git-Objekte, entfernte Ref-Stände und nicht erfasste externe Ablagen sind
  damit nicht vollständig ausgeschlossen. Fehlende öffentliche Issues/PRs wurden über
  die GitHub-Inventare geprüft; externe Forks oder lokale Fremdkopien nicht.
- Aktuelle Projektdateien und Herkunftsbelege wurden auf offensichtliche Fremdcodekopien
  geprüft. Lizenzmetadaten von 86 lokal installierten Distributionen wurden erfasst;
  dies ist keine vollständige plattformübergreifende Rechtsprüfung aller Abhängigkeiten.

Die privaten Auditdownloads enthalten potenziell sensible historische Daten und gehören
nicht ins Repository. Auch vollständige Scannerberichte werden nicht veröffentlicht.

## Befunde und Entscheidungen

Apache-2.0 gilt für den eigenen Projektcode und das optionale Beispiel. LICENSE und
Paketmetadaten werden in den Build aufgenommen. Bestehende Release-Dateien bis 0.30.0
wurden vor dieser Entscheidung gebaut und enthalten diese Lizenzkennzeichnung nicht.
Sie werden nicht stillschweigend ersetzt; die erste öffentliche Downloadempfehlung sollte
auf einen neuen, geprüften und eindeutig lizenzierten Patch-Release zeigen.

Die aktuelle README wird auf das gemeinsame Paket mit optionalem Schreiben korrigiert.
Unnötige Angaben zum Testnetz, lokalen Stack-Konflikten und konkreten Betreiberrollen
werden in der aktuellen Dokumentation verallgemeinert. Generische Kontobezeichnungen,
synthetische Ticket-IDs und technische API-Belege bleiben als Testnachweise erkennbar.

**Gegenargument zur sofortigen Freigabe:** Eine bereinigte aktuelle Fassung entfernt
keine alten Inhalte. Die Git-Historie enthält weiterhin frühere Netz-/Betriebsangaben
und Commit-Autoreninformationen; alte CI-Protokolle bleiben ebenfalls erhalten. Beim
Wechsel auf öffentlich werden auch Actions-Historie und Protokolle sichtbar.
Der Inhaber muss diese Restoffenlegung bewusst akzeptieren oder eine gesondert
beauftragte Bereinigung festlegen. Es wurde keine Historie umgeschrieben und nichts aus
GitHub gelöscht. Eine Geheimnisprüfung allein entscheidet diese Datenschutzfrage nicht.

## Ablauf mit dem Projektinhaber

1. Änderungen, Prüfergebnisse und verbleibende historische Offenlegung gemeinsam prüfen.
   Keine erneute Lizenzwahl nötig: Apache-2.0 ist entschieden.
2. Reguläre Qualitätssuite und Paketprüfungen abschließen; Commit auf main und CI prüfen.
3. Einen neuen Patch-Release mit eingebettetem Lizenztext und SHA-256 bauen, testen und
   veröffentlichen. Alte Release-Tags bleiben unverändert. Downloadanleitung aktualisieren.
4. Historie/alte Releases/Actions und Commit-Autoren für öffentliche Sichtbarkeit bewusst
   bestätigen. Falls Bereinigung gewünscht ist: konkreten Umfang vor Löschungen oder
   Historienumschreibung festlegen.
5. Repository über GitHub Settings → General → Danger Zone → Change repository visibility
   auf Public setzen. Vorher Folgen auf der Bestätigungsseite lesen.
6. Unter Settings → Code security die private Schwachstellenmeldung aktivieren und den
   Link aus SECURITY.md prüfen. Keinen öffentlichen Schwachstellen-Testbericht anlegen.
7. Ohne Anmeldung README, Lizenz, Quellcode, Release-Download und Prüfsumme prüfen; danach
   erst die Veröffentlichung bekanntgeben. PyPI-Veröffentlichung ist ein separater Schritt.

Quellen: [Apache-Lizenz anwenden](https://www.apache.org/legal/apply-license.html),
[GitHub-Sichtbarkeit und Folgen](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).
