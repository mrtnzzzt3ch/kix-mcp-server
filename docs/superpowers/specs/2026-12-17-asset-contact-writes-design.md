# D2b: einzelne Kontaktreferenzen in Assets schreiben (Entwurf)

Entwurf im Abendlauf 17.12.2026, aufbauend auf D2a (PR #3, nur lesen) und dem Muster von
D1/0.33 (`choice_guard`, `KIX_WRITE_ASSET_CHOICE_FIELDS`). Martin will ausdrücklich auch das
Schreiben entwickeln. **Dieser Entwurf ist noch nicht implementiert** und keine Live-Freigabe.
Belege: [API-Analyse, Abschnitt D2b](../../development/kix-api-analysis.md).

## Umfang

- Nur einzelne `Contact`-Blätter (CountMax 1, ohne Sub) unter einfachen Dummy-Gruppen
  (CountMax 1), dieselbe Strukturprüfung wie D2a. Keine Mehrfachwerte, wiederholten Gruppen,
  Organisation-/User-/Ticket-/CIClassReference-Typen.
- **Keine neue KIX-Route.** Geschäfts-POSTs bleiben die seit 0.11 belegten
  POST /cmdb/configitems und POST /cmdb/configitems/{id}/versions. Kontaktprüfung nur über das
  seit 0.12 belegte GET /contacts/{contactId} mit fester Projektion `Contact.ID,Contact.ValidID`
  (keine Namen, keine E-Mail, keine Includes). Neue feste Writer-Client-Methode, nicht der
  Leser-`ContactClient` und nicht dessen Leserkonto.
- Writerprofil `KIX_WRITE_ASSET_CONTACT_FIELDS`, standardmäßig `{}`:
  `{"<ClassID>": {"<Pfad>": {"contact_ids": [<positive int>, …]}}}`, ≤10 Klassen,
  1–20 Pfade je Klasse, 1–100 eindeutige IDs je Pfad. Getrennt von `KIX_WRITE_ASSET_FIELDS`;
  Pfad muss zusätzlich dort freigegeben sein (wie D1). Kein Fallback auf
  `KIX_ASSET_CONTACT_FIELDS` (Leser) oder Kontaktlesekonto.
- Argument in bestehenden `attributes`: typisiert `{"contact_id": <positive int>}`. Keine
  Namens-, E-Mail- oder Loginauflösung (Backend-`ImportValuePrepare` wird **nicht**
  nachgebildet), keine Text-→Integer-Umdeutung, kein Leeren (`null`/`""` abgewiesen).
- Optionaler `contact_guard` an neuen Plänen mit nichtleeren Contact-Werten: Profilhash,
  `after: {Pfad: {contact_id, valid_id}}` für **alle** nichtleeren Contact-Werte der Payload
  (geändert und erhalten), `before` nur für ausgewählte geänderte Pfade
  (`{contact_id|null, status: available|invalid|unavailable|missing}`). `None` wird
  ausgelassen → alte Plan-, Workbench- und Dialogprofil-Digests bleiben unverändert.
- Vorschau zeigt nur ausgewählte Vorher-/Nachher-IDs mit Gültigkeitsstatus, nie Namen und
  nie unselektierte Bestandswerte.

## Ablauf

1. **Validate/Prepare:** Schema binden, alle nichtleeren Contact-Werte der Payload (neu und
   erhalten) gegen Profil/ID-Liste prüfen, jede eindeutige ID einmal per GET lesen
   (max 20 Felder, max 40 GETs inkl. Vorher, abschließendes Schema-GET, kooperatives
   30-s-Budget). Antwort-ID binden; nur ValidID 1 gilt als gültig; 403/404 blockieren
   (Vorher-Anzeige: `unavailable`); 401/andere Fehler abbrechen.
2. **Approve (offline):** zusätzlich Profilhash gegen aktuelle lokale Writer-Policy.
3. **Execute:** vor Pending/POST Profil, Kontakte und Schema erneut binden und mit dem Guard
   vergleichen; Drift blockiert ohne Persistenzänderung. Danach Pending, genau ein POST.
4. **Rückprüfung:** Data enthält an jedem Contact-Pfad dieselbe logische ID (Integer oder
   kanonischer Dezimalstring), danach erneute Kontaktbindung. Abweichung/Fehler nach POST →
   Pending bleibt unklar, kein Retry, kein Ersatzplan.
5. TTL 15 Min, Approval/Pending/Zielsperren/historische Quittung unverändert.

Wertform beim Schreiben: neue Werte als JSON-Integer (wie D1); beobachtete Bestandswerte
behalten ihre kanonische Darstellung (Integer oder String), damit unveränderte Felder keinen
Typwechsel erzeugen. Bestehende Assets mit nichtleeren Contact-Daten sind bisher nicht
aktualisierbar (komplexe/unklare Daten blockieren); mit D2b nur, wenn alle Contact-Pfade
profiliert und gültig sind.

## Integrationsentscheidung Schema (offen für Umsetzung)

`AssetField.supported` bleibt für Contact **false**. Würde das Schema Contact allgemein als
unterstützt markieren, würde es auch für Leser-`KIX_ASSET_FIELDS`, Identifikation,
Systemanalyse-Abgleich und `prepare-update` nutzbar – entgegen D2a. Der Planfingerprint
(`schema_hash`) hängt nur an der Rohdefinition und wäre nicht betroffen; das Risiko ist
Verhalten, nicht Digest. Deshalb erhalten `validate_paths`, `validate_value`, `flat_data`,
`build_data` und `equivalent_data` im Writer eine explizite, aus dem Kontaktprofil
abgeleitete Menge zulässiger Contact-Pfade; ohne diese Menge bleibt alles wie heute
(Bestandstests unverändert). Nichtleere, nicht profilierte Contact-Daten blockieren weiter.

## Nicht im Umfang

Leeren/Entfernen von Kontakten, Kontaktsuche/-auswahllisten, Namensanzeige, Desktopdialog-
felder (folgen nach Review), Live-Tests, Organisation-Referenzen, Roadmap F (Link-Writes).

## Gegenargumente und Risiken (Advocatus Diaboli)

- **Backend prüft beim Update nicht** (Quelltext: `_CheckConfigItemVersion` ohne Definition).
  Die Client-Vorabprüfung ist dann die einzige Existenz-/Gültigkeitsprüfung, aber nicht
  atomar: Ein Kontakt kann zwischen GET und POST ungültig werden. Keine Garantie behaupten.
  Gleichzeitig ist das ein Argument *für* D2b: freie Text-Payloads wären hier gefährlicher.
- **Writer braucht Kontakt-Leserechte.** Das erweitert die minimalen Rechte des Writer-Kontos
  (bisher nur CMDB). Alternative „nur Backend-Validierung“ verworfen, weil sie beim Update
  laut Quelltext fehlt. Martin/Betreiber muss die Rolle bewusst ergänzen; keine automatische
  Rechteänderung. Fehlende Rechte blockieren vor POST.
- **Personenbezug:** Eine Asset–Kontakt-Zuordnung ist personenbezogen. Deshalb explizite
  ID-Allowlist statt freier IDs, keine Namen/E-Mail in Vorschau oder Plan; private Pläne
  enthalten trotzdem IDs (bestehende 0600-Ablage).
- **ValidID-Annahme:** Backend vergleicht den Valid-*Namen* `valid`; Client kennt nur ValidID.
  ValidID 1 ist Standard, nicht universell belegt. Konservativ nur 1 akzeptieren; andere
  Installationen werden eher blockiert als falsch zugelassen.
- **Retain-Werte streng:** Erhaltene Kontakte müssen ebenfalls in der Allowlist stehen und
  gültig sein (D1-konsistent). Gegenargument: Das blockiert Updates anderer Felder, sobald ein
  Bestandskontakt ungültig wurde, obwohl das Backend ihn beim Update nicht prüfen würde.
  Alternative (unveränderte Bestandswerte nur erhalten, nicht prüfen) ist bequemer, würde
  aber ungeprüfte Referenzen in einer neuen, vom Writer verantworteten Version bestätigen.
  **Entscheidung für Martin**; Entwurf wählt die strenge Variante.
- **JSON-Typ der ID** nach Speichern unverifiziert → Rückprüfung vergleicht logisch, nie Text.
- **Alte Pläne/Digests:** neues Feld nur bei Bedarf gesetzt, `exclude_if None`; Tests müssen
  bestehende Digest-Fixtures unverändert bestätigen. Choice- und Contact-Guard unabhängig.
- **Aufwand/Fehlerfläche:** Fünf Integrationsstellen (validate, prepare create/update,
  execute create/update) plus Rückprüfung; ein vergessener Pfad wäre eine Umgehung. Tests
  müssen jede Stelle mit manipuliertem Profil, Kontakt-Drift und 403/404/401 abdecken.
- **Nutzen vs. Risiko:** Ohne Kontakt-Writer bleiben Assets mit Kontakten im Writer komplett
  gesperrt. Das ist sicher, aber für die CMDB-Pflege ein echter Mangel; daher sinnvoll,
  aber nur als opt-in mit leerem Default.
