# Paket C: lesende Asset-Identifikation

Beauftragter Entwurf im Chat, Umsetzung ausdrücklich freigegeben. Keine Erweiterung D–G.

- AssetField.searchable bool/null ergänzen, fehlend bleibt unbekannt. Raw-Definition-
  Fingerprint und gespeicherte Pläne/Digests unverändert. Strenge 0/1/bool/None-Prüfung.
- Eigenes KIX_ASSET_IDENTITY_FIELDS-Profil pro Klasse, standardmäßig leer. Ausgewählte
  Attributpfade müssen zusätzlich im vorhandenen Leser-Wertprofil stehen. Kein Writer-
  oder Schema-Opt-in als Ersatz. Keine frei erfundenen Semantik-/Feldzuordnungen.
- kix_identify_asset(class_id, identifiers=None, asset_number=None) im Modul assets;
  insgesamt1..3 Kriterien. Strikte begrenzte druckbare Strings ohne Rand-Whitespace,
  keine implizite IP/MAC/Hostname/Seriennummer-Normalisierung. Nur einzelne Text-Blätter
  unter nicht wiederholten Dummy-Gruppen, supported und Searchable=true.
- Schema und getrennte EQ-Suchen lesen; CurrentVersion.Data.<geprüfter Pfad>, ClassID EQ
  NUMERIC, feste ConfigItemID-Sortierung. Pro Kriterium5 Treffer, höchstens10 eindeutige
  Kandidaten. Volle Seiten und abgeschnittene Union bedeuten unvollständig, keine Retry-
  oder automatische Folgeseite. API-EQ ist Kandidatensuche; lokaler Vergleich strikt.
- Je Kandidat Metadaten lesen, bei Attributkriterien gebundene letzte Version lesen,
  Metadaten erneut prüfen. Versionsschema muss aktuellem Schema entsprechen. Quelle-
  und Zielklasse strikt binden. Keine fremden/unselektierten Werte ausgeben.
- Suchfehler und401/Transport/Datenfehler abbrechen; Ziel403/404 unavailable, Drift
  ohne Vergleichswerte. Finale Schema-/lokale Profilprüfung vor Ausgabe. Keine atomare
  Momentaufnahme oder vollständige Sicht behaupten.
- Outcomes beziehen sich auf lokal bestätigte Übereinstimmung aller Kriterien:
  no_visible_candidate, one_visible_candidate, multiple_visible_candidates;
  split_matches wenn jedes Kriterium Treffer, aber keine gemeinsame Identität hat;
  incomplete bei fehlender Rückprüfung oder Ergebnisgrenzen. Teilkandidaten separat sichtbar.
- Höchstens37 HTTPs inklusive Auth/Logout (2 Schema +3 Suche +10*3 Kandidaten +2 Session).
  Kooperatives30-s-GET-Budget, Auth/Logout separate konfigurierte Timeouts. Kein Schreiben.
- Native macOS/Linux-STDIO/CLI-Nachweise und Desktop-Konfiguration aktualisieren;
  Betreiber-/GUI-/Live-Nachweise separat. Keine produktiven Zugriffe für Entwicklung.

Risiken: Sichtbarkeit ist kein Vollständigkeits-/Identitätsbeweis; Seriennummern können
mehrdeutig und Hostnamen veraltet sein. Ergebnis bleibt eine Auswahlhilfe, keine Freigabe.
