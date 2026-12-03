# D1: einzelne GeneralCatalog-Auswahlfelder

Entwurf im Chat, Umsetzung ausdrücklich beauftragt. Keine Referenzen, DynamicField-Selects,
Mehrfachauswahl, wiederholten Gruppen, automatischen Leerwerte oder Live-Änderungen.

- Einzelne GeneralCatalog-Blätter unter einfachen Dummy-Gruppen unterstützen; Input.Class
  als bounded catalog_class anzeigen. Raw-Definitionsfingerprint unverändert.
- Reader: KIX_ASSET_CHOICE_FIELDS bindet Klasse/Feldpfad an Katalogklasse; Werte benötigen
  zusätzlich vorhandene KIX_ASSET_FIELDS. Neues kix_list_asset_field_choices liest nur
  gültige Einträge (ValidID1 wie Backend ItemList), begrenzte feste Suche/Projektion.
- Writer: KIX_WRITE_ASSET_CHOICE_FIELDS bindet Klasse/Feld an catalog_class und item_ids.
  Auswahlargument typisiert als {catalog_item_id: positive integer}; keine Namensauflösung,
  Integerumdeutung von Text oder Leeren. Beobachtete kanonische String-/Integer-IDs intern
  erhalten, Rückprüfung vergleicht ausschließlich bei GeneralCatalog dieselbe logische ID.
- Alle nichtleeren Payload-Auswahlfelder müssen profiliert und gültig sein, auch erhaltene.
  Alte nicht mehr gültige IDs dürfen explizit ersetzt werden; keine stille Reparatur.
- Neuer optionaler choice_guard an Plänen mit nichtleeren Auswahlwerten: Profilehash,
  aktuelle gültige Einträge für gesamte Payload und Vorheranzeige nur geänderter Felder.
  None auslassen; alte Plan-/Workbenchprofile-Digests unverändert. Vorschau zeigt nur
  ausgewählte Vorher-/Nachher-IDs mit gebundenen Namen/Gültigkeit, nie fremde Bestandswerte.
- Offline approve prüft zusätzliche lokale Policybindung. Execute prüft Katalog/Schemen
  vor Pending/POST erneut, danach Data und Katalogbindung; Drift/Fehler nach POST unklar.
  TTL/Approval/Pending/Zielsperren/Quittungswiederholung unverändert.
- Max20 nichtleere Auswahlfelder pro Payload, max40 eindeutige Item-GETs inkl. Vorher,
  plus abschließendes Schema-GET je Bindungsphase. Kooperatives30-s-GET-Budget.
- Reader-Ausgabe ergänzt gebundene IDs/Namen/available/invalid/unavailable/missing;
  Ziel403/404 nur bei Bestandslabelauflösung unavailable;401/sonstige Fehler abbrechen.
- Desktopfelder Reader-/Writer-getrennt; Workbench neue leere Policyfelder auslassen.
  Native macOS/Linux-STDIO-/CLI-Prüfung mit synthetischen Auswahlwerten ergänzen.

Risiken: Kataloglabel/-gültigkeit kann sich nach jedem GET ändern, keine atomare Garantie.
Nicht unterstützte/ungültige Bestandsdaten blockieren statt versteckter Payloadänderung.
