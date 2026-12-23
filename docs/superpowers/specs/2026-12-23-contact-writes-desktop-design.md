# D2b im Desktop-Paket und in der Workbench (Entwurf und Umsetzung)

Abendlauf 23.12.2026, Roadmap Schritt 2 („Workbench-Helfer und Desktop-Paket für D2b“).
Reine Verdrahtung der seit 0.39 vorhandenen Kontaktprüfung. **Keine neue KIX-Route, kein neues
Werkzeug, keine Live-Freigabe.** Belege zu D2b selbst:
[D2b-Entwurf](2026-12-17-asset-contact-writes-design.md), Live-Test vom 19.12.2026.

## Ausgangslage

`AssetWriteSettings.asset_contact_fields` (0.39) wirkt nur im Legacy-Betrieb über
`KIX_WRITE_ASSET_CONTACT_FIELDS`. Workbench-Profil und Paketdialog reichten das Feld nicht
durch; dort war jedes Contact-Blatt „unsupported“. Ein Plan mit `contact_guard` wäre im Helfer
an der fehlenden Richtlinie gescheitert.

## Umfang

- `AssetPolicy.contact_fields` im Workbench-Profil: Klasse → Pfad → `{contact_ids}`, dieselbe
  `ContactFieldPolicy` und dieselben Grenzen wie im Legacy-Betrieb. Leer wird ausgelassen
  (`exclude_if`), damit gespeicherte Profile, Dialog-Momentaufnahmen und `profile_sha256`
  bestehender Pläne unverändert bleiben.
- Jeder Kontaktpfad muss auch in `asset.fields` stehen (gleiche Regel wie
  `KIX_WRITE_ASSET_FIELDS`).
- Paketdialog: ein optionales Textfeld `asset_contact_fields` (JSON, wie das bestehende Feld
  für Auswahlwerte). Fehler sperren nur die Assetfunktionen und nennen keine Rohwerte.
- `policy_settings` (Offline-Freigabe im Helfer) und `settings_values` (Ausführung) reichen
  die Richtlinie durch; der bestehende `contact_guard`-Vergleich greift damit auch dort.

## Bewusst nicht enthalten

- **CMDB-Profil:** kennt keine Kontaktfreigabe. Dialogfeld plus CMDB-Profil wird beim Start
  abgelehnt, ein Betreiberprofil mit Kontakten plus CMDB-Profil ebenso, und eine
  Momentaufnahme mit `cmdb_profile_path` und Kontakten ist ungültig. Eine Erweiterung des
  CMDB-Profilformats wäre ein eigener Schritt mit Formatentscheidung.
- **D2a im Dialog:** kein Leserfeld für `contact_references`. Die Vorschau zeigt vorher/nachher
  ohnehin; ein Leserfeld ist eine getrennte Berechtigung und ein eigener kleiner Schritt.
- Interaktive Profilanlage im alten Helfer-Setup fragt nicht nach Kontakten; dort bleibt der
  Weg über die Profildatei.

## Gegenargumente (Advocatus Diaboli)

- *Ein weiteres JSON-Feld im Dialog ist fehleranfällig.* Stimmt; es folgt aber dem vorhandenen
  Auswahlwerte-Feld, und ein Tippfehler sperrt nur Assetfunktionen, statt etwas freizugeben.
  Eine einfachere Syntax (`4:Pfad=42,43`) wäre möglich, hätte aber zwei Formate für dieselbe
  Richtlinie erzeugt.
- *Ohne D2a-Leserfeld sieht man im Paket den Bestand nicht.* Für eine Änderung zeigt die
  Vorschau `before`; für reines Nachsehen fehlt es. Offen als Folgeschritt.
- *Synthetische Tests beweisen den echten Dialog nicht.* Richtig: Formularanzeige in Claude
  Desktop und ein Lauf gegen das Testsystem stehen aus und sind in der Roadmap offen.

## Tests

`tests/test_desktop_contacts.py`: Formular → Richtlinie, acht Fehlformen, leeres Feld,
unveränderte Profilform, CMDB-Konflikte (Dialog, Betreiberprofil, Momentaufnahme),
Betreiberprofil als Quelle, Bindung im Paketprozess ohne Leserfreigabe, und der Ablauf
Vorschlag → Helferfreigabe ohne Netzwerk → Ausführung mit Rückprüfung in der Workbench.
