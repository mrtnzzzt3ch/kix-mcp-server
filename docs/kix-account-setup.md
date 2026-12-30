# KIX vorbereiten: Lesekonto, Schreibkonto und Rollen

**Hier beginnen, bevor du die Zugangsdaten im MCP-Client einträgst.** Die Einrichtung
übernimmt ein KIX-Administrator im Agentenportal. Der MCP-Server legt keine Nutzer oder
Rollen an und ändert keine Berechtigungen.

Für reine Recherche genügt **ein Lesekonto**. Nur wenn du Änderungen nutzen möchtest,
kommt **ein getrenntes Schreibkonto mit eigenem Passwort** hinzu. Die folgenden Namen
sind frei wählbare Beispiele, keine vorhandenen Konten oder Rollen einer Testinstallation.

## 1. Diese Konten und Rollen vorsehen

| Zweck | Beispiel-Login | Zugeordnete Rollen | Im Paketdialog verwenden |
| --- | --- | --- | --- |
| Recherche | `example-reader` | automatisch `Agent User` + eigene Rolle `MCP Recherche` | KIX-Lesekonto / Passwort |
| Optional: interne Notizen | `example-writer` | automatisch `Agent User` + `MCP Recherche` + eigene Rolle `MCP Notizen` | Separates Schreibkonto / Passwort |

Die Recherche-Rolle gibt ausschließlich die unten ausgewählten Leserechte hinzu.
Die Notizrolle wird **nur dem Schreibkonto** zugewiesen. Beide Konten erhalten weder
`Superuser`/`System Admin` noch pauschal `Ticket Agent`, `Asset Maintainer` oder andere
Bearbeiterrollen. Bestehende Rollenzuordnungen nicht ungeprüft übernehmen.

`Agent User` wird durch die Auswahl des Zugangs **Agentenportal** automatisch gesetzt;
diese Basisrolle nicht zusätzlich von Hand zuordnen. Ein bloßer Kontakt oder ein reiner
Self-Service-Nutzer ersetzt das Agentenkonto nicht.
[Offizieller Ablauf für Nutzer](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/nutzer.html).

## 2. Eigene Recherche-Rolle anlegen

1. Im **Admin-Modul → Nutzerverwaltung → Rollen/Berechtigungen** eine neue Rolle anlegen.
2. Name beispielsweise **MCP Recherche**, **Nutzungskontext Agentenportal**, Gültigkeit
   **gültig**. **Zugang zum Admin-Modul erlauben** ausgeschaltet lassen.
3. Unter **Berechtigungen** die benötigten Einträge aus der Tabelle ergänzen. Für jeden
   Eintrag **Typ**, **Ziel** und die einzelnen Rechte wählen. `READ` bedeutet nur das
   Lese-Häkchen; `CREATE`, `UPDATE` und `DELETE` bleiben dort leer.
4. Rolle speichern. Die Nutzerzuordnung erfolgt in Schritt 3.

### Leserechte nach Funktionsumfang

Dies ist eine **Konfigurationsvorlage für die Ressourcenebene**, kein universelles
Importprofil. Vorhandene Objekt-/Eigenschaftsregeln und weitere Basisberechtigungen der
Zielinstanz bleiben wirksam. Keine unten genannten Platzhalter wörtlich eintragen.

| Benötigte Funktion | Typ | Ziel | Recht |
| --- | --- | --- | --- |
| Tickets, Artikel und Historie lesen | Ressource | `/tickets` | READ |
| Ticketzugriff in ausgewählten Teams | Base::Ticket | tatsächlich freigegebene Team-/Queue-ID; je Team ein Eintrag | READ |
| Queue-/Status-/Prioritäts-/Typnamen auflösen | Ressource | `/system/ticket` sowie `/system/ticket/queues`, `/system/ticket/states`, `/system/ticket/priorities`, `/system/ticket/types` | jeweils READ |
| Vererbung dabei begrenzen | Ressource | `/system/ticket/*` | keines (leerer Eintrag) |
| Assets auflisten, suchen und einzeln lesen | Ressource | `/cmdb` sowie `/cmdb/configitems` | jeweils READ |
| Asset-Basiszugriff | Base::Asset | freigegebener Klassenumfang nach lokaler Rechtekonfiguration | READ |
| Kontakte lesen | Ressource | `/contacts` | READ |
| Organisationen lesen | Ressource | `/organisations` | READ |
| Nur FAQ-Kategorien lesen | Ressource | `/system/faq` sowie `/system/faq/categories` | jeweils READ |
| Optional: Bearbeiter-Logins in Historien auflösen | Ressource | `/system/users` | READ; im belegten Stand bereits über `Agent User` vorhanden, vor Ergänzung prüfen |
| Optional: Ticket–Asset-Verknüpfungen lesen | Ressource | `/links` | READ |
| Optional, nur Schreibkonto: Kontaktreferenzen in Assets schreiben (D2b) | Ressource | `/contacts` | READ |
| Optional, nur Schreibkonto: Verknüpfungen anlegen/entfernen (F1) | Ressource | `/links` | READ, CREATE, DELETE – eigene Rolle nur für das Schreibkonto |
| Optional: Asset-Schema/Attribute lesen | Ressource | `/system/cmdb` sowie `/system/cmdb/classes` | jeweils READ |

READ auf einer Ressource kann auf Unterressourcen vererbt werden. Vorhandene speziellere
Regeln können den Zugriff verändern. Die expliziten Zwischenebenen unter `/system` sind
wichtig: Ein Recht nur auf einem tiefen Pfad kann bei fehlenden Elternrechten wirkungslos
bleiben. Ohne den leeren Eintrag `/system/ticket/*` erbt das Konto das READ von
`/system/ticket` auf alle weiteren Unterressourcen; die KIX-Standardrollen begrenzen das genauso.
`Agent User` liefert im geprüften Auslieferungsstand READ auf `/system`, aber
keinen pauschalen Zugriff auf `/system/*`.

**Umfang bewusst festlegen:** `Base::Ticket` mit Ziel `*` bedeutet alle Teams und ist keine
empfohlene Voreinstellung. Bei `Base::Asset` den lokal unterstützten Klassenumfang prüfen;
auch dort ist ein globales Ziel keine Einschränkung auf einzelne Klassen. Keine zusätzlichen
Base-Typen für Kontakte/Organisationen aus Objektnamen erfinden; lokale Rechtefilter prüfen.
Die Bearbeiterauflösung ist eine optionale MCP-Funktion. KIX-seitig gewährt `Agent User`
im belegten Auslieferungsstand bereits READ auf `/system/users`. Das Weglassen des
Tabelleneintrags aus der eigenen Rolle entzieht dieses geerbte Recht nicht. Es kann mehr
Nutzerdaten zugänglich machen als die enge MCP-Ausgabe von ID/Login; den effektiven
Basisrollenumfang deshalb unabhängig von den aktivierten MCP-Funktionen prüfen.

**Woher kommen die IDs?** Das gewünschte Team unter **Admin → Ticket → Teams**, eine
Klasse unter **Admin → Assets → Asset Klassen** öffnen. Die Objekt-ID steht je nach Ansicht
in der URL bzw. im Linkziel beim Darüberfahren mit der Maus. Ticket-ID und Ticketnummer
sind unterschiedliche Werte. Details: [KIX-Anleitung zum Ermitteln von IDs](https://docs.kixdesk.com/start/de/administration/grundlagen/ids-von-objekten-ermitteln.html).

`kix_check_connection` prüft immer fünf Sammlungen: Tickets, Assets, Kontakte,
Organisationen und FAQ-Kategorien. Für fünf erfolgreiche Proben braucht das Lesekonto
Zugriff auf alle fünf Bereiche. Wer nur Tickets freigeben möchte, muss nicht für eine
komplett grüne Diagnose zusätzlich Kontakte oder Assets öffnen; verweigerte Proben dann
als absichtliche Einschränkung dokumentieren. Artikel, Einzelobjekte und sämtliche
Funktionen sind durch diesen Verbindungstest noch nicht geprüft.

### Geerbte Nebenrechte kontrollieren

Die Kombination aller zugewiesenen Rollen zählt. Ein leeres Schreib-Häkchen in einer
eigenen Rolle entfernt kein Schreibrecht aus einer anderen Rolle. Eine ausdrückliche
DENY-Regel sperrt dagegen den gesamten betroffenen Zugriff, einschließlich READ.
[Offizielles Berechtigungskonzept](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/rollen-berechtigungen/berechtigungskonzept.html).

Im [gepinnten offiziellen Auslieferungsstand](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/scripts/database/kix-initial_insert.xml)
enthält `Agent User` auch Watcher-Rechte; `Ticket Reader` enthält Artikel-Flag-Schreibrechte
und `FAQ Reader` enthält Vote-Rechte. Daher die Standardrollen nicht allein wegen ihres
Namens als strikt lesend betrachten. Für dieses eigene MCP-Profil ergänzen:

| Typ | Ziel | Recht | Wirkung |
| --- | --- | --- | --- |
| Ressource | `/watchers` | DENY | Sperrt Watcher-Zugriff aus der Basisrolle; MCP benötigt ihn nicht |
| Ressource | `/tickets/*/articles/*/flags` | DENY | Sperrt Artikel-Flags; MCP setzt keine Flags |

Die Sternchen sind hier **KIX-Regelmuster**, keine einzutragenden Objekt-IDs und keine
zusätzlichen MCP-Endpunkte. Standardrollen dafür nicht global bearbeiten, weil andere
Nutzer von ihnen abhängen. Authentifizierung und eigene Session bleiben erforderlich;
keine pauschale DENY-Regel auf `/auth` oder `/session` setzen. Auch mit diesem Profil ist
keine vollständige Schreibfreiheit des KIX-Kontos außerhalb der MCP-Werkzeuge zugesichert.
FAQ-Artikel und Anhangsmetadaten bleiben unabhängig davon gesondert geschützt.

## 3. Das Lesekonto anlegen und zuordnen

1. **Admin-Modul → Nutzerverwaltung → Nutzer → Neuer Nutzer** öffnen.
2. Erforderliche Stammdaten ausfüllen; eine vom Betreiber verwaltete technische Identität
   statt eines persönlichen Administratorkontos verwenden.
3. Unter **Zugang** das **Agentenportal** auswählen, eindeutigen Login und eigenes starkes
   Passwort setzen. Kein Self-Service-Zugang für diesen Ablauf erforderlich.
4. Zusätzlich zur automatisch gesetzten Basisrolle ausschließlich **MCP Recherche** zuordnen.
   Nicht versehentlich weitere Bearbeiter-/Adminrollen auswählen.
5. Gültigkeit **gültig**, speichern. In der Nutzerdetailansicht die Rollen erneut kontrollieren.

Passwort im Passwortmanager bzw. im sensiblen lokalen Konfigurationsfeld aufbewahren,
nicht in diesem Leitfaden, Screenshots, Chat oder Repository. Nach Rollenänderungen neu
anmelden; alte Sitzungen sind kein zuverlässiger Test der neuen Zuordnung.

## 4. Optional: Schreibkonto zunächst nur für interne Notizen

Zunächst das zweite Konto wie in Schritt 3 anlegen, beispielsweise `example-writer`, mit
**eigenem** Passwort und den Rollen `Agent User` + `MCP Recherche`. Dann eine zusätzliche
Rolle **MCP Notizen** erstellen und **nur diesem Konto** zuweisen.
Auch diese Rolle erhält den Nutzungskontext **Agentenportal** und keinen Admin-Modul-Zugang.

### Begrenzter Start an einem ausdrücklich ausgewählten Testticket

Für den ersten Aufbau ist eine Freigabe für ein einzelnes geeignetes Ticket leichter
zu überblicken als eine globale Bearbeiterrolle. `<TICKET_ID>` und `<QUEUE_ID>` anhand
dieses Tickets ermitteln und in den Zielen durch echte positive IDs ersetzen:

| Typ | Ziel | Rechte |
| --- | --- | --- |
| Ressource | `/tickets/<TICKET_ID>` | CREATE, READ, UPDATE |
| Ressource | `/tickets/<TICKET_ID>/articles` | READ, CREATE |
| Base::Ticket | `<QUEUE_ID>` | READ, UPDATE |

READ auf `/tickets` kommt aus `MCP Recherche`. CREATE wird hier nur am konkreten
Ticketpfad gesetzt: Im gepinnten Backend kann es sonst beim Übergang vom Elternpfad mit
READ/UPDATE zum Artikelpfad mit CREATE/READ verloren gehen. Die Sammlung `/tickets`
erhält dadurch kein CREATE-Recht für neue Tickets. Diese Einträge sind ein **zu prüfender
Ausgangspunkt für die eigene Installation**, kein bestätigtes Minimalprofil sämtlicher
KIX-Versionen. Weitere explizite Objekt-/Eigenschaftsregeln können den Ablauf begrenzen.

**Warum UPDATE, obwohl nur eine Notiz hinzukommt?** Der belegte Backendablauf prüft bei
einer schreibenden Unterressource zusätzlich die PATCH-Berechtigung des übergeordneten
Tickets. CREATE auf dem Artikelpfad allein beweist deshalb keine ausreichenden Rechte.
[Backendbeleg und Grenzen](kix-api-analysis.md#artikelanlage-zusätzliche-rechte-am-übergeordneten-ticket).
Das gewährte Ticket-UPDATE kann bei direkter API-Nutzung auch andere Ticketänderungen
ermöglichen. „Nur Notizen“ ist die aktivierte MCP-Funktion, keine garantierte KIX-Rollengrenze.

Für mehrere Tickets erst den gewünschten Team-/Objektumfang festlegen und danach die
Zielregeln erweitern. `/tickets/*` mit UPDATE erweitert die Ressourcenberechtigung auf
viele Tickets; eine zusätzliche Base-/Objektbegrenzung muss dazu passen. Nicht einfach
`Ticket Agent` oder `*` auf allen Ebenen zuweisen, um einen 403-Fehler zu beseitigen.

### Weitere Schreibfunktionen später getrennt freigeben

| Gewünschte Operation | Zusätzlicher Rechtebereich, vor Aktivierung zu prüfen |
| --- | --- |
| Ticket anlegen | CREATE auf `/tickets`, passende Ticket-Basisrechte und interne Artikelanlage; [Details](mcp-ticket-creation.md) |
| Ticketstatus ändern | UPDATE am begrenzten Zielticket, Ticket-Basisrechte und lesbarer Zielstatus; [Details](ticket-state-changes.md) |
| Ticketfelder ändern (opt-in, unveröffentlicht) | wie Statusänderung, zusätzlich READ auf die Einzelrouten `/system/ticket/queues`, `/priorities`, `/types` und für Besitzer/Verantwortlichen `/system/users`; nicht live belegt; [Details](ticket-field-changes.md) |
| Asset anlegen | CREATE auf `/cmdb/configitems`, dazu `Base::Asset` mit CREATE und READ für **jede** Klasse, in der angelegt wird (Ziel: Klassen-ID oder `*`); [Details](asset-details-and-writes.md) |
| Asset ändern | CREATE auf der Versions-Unterressource des erlaubten Assets sowie erforderlicher Eltern-/Klassenzugriff; [Details](asset-details-and-writes.md) |

Diese Tabelle ist keine fertige Rollen-Importdatei. Insbesondere schreibt die Assetänderung
eine Version per POST; eine pauschale Annahme „Änderung braucht nur UPDATE“ wäre falsch.
Jede Erweiterung braucht eine eigene KIX-Rechteprüfung und passende Paketgrenzen.

## 5. Im MCP-Client eintragen und ohne Geschäftsänderung prüfen

1. Im [Paketdialog](package-dialog.md) API-Adresse und **Lesekonto** eintragen. Schreibschalter
   zunächst aus lassen. `server_info` ist nur lokal; anschließend `kix_check_connection` nutzen.
2. Ein bereits vorhandenes erlaubtes Ticket und gegebenenfalls Asset begrenzt lesen.
   Keine neuen Geschäftsobjekte nur für einen Rechtebeweis anlegen.
3. Optional das **Schreibkonto** in den getrennten Writer-Feldern eintragen. Änderungen und
   zunächst ausschließlich **interne Notizen** aktivieren. Die echten Kanal-/Agent-Absendertyp-
   IDs sowie Queue-/Ausgangsstatus-/Prioritäts-/Tickettyp-Listen im Dialog hinterlegen.
   Keine Beispieldaten oder fremden IDs blind übernehmen.
4. `kix_writer_info` auf Konfigurationsfehler prüfen. Das ist kein Login-/Rechtetest.
   Eine ausdrücklich beauftragte Notizvorbereitung liest das Ziel mit dem Schreibkonto
   und erzeugt nur einen lokalen Vorschlag; Auth/Logout sind dabei Session-Seiteneffekte.
5. Eine erfolgreiche Vorbereitung beweist weder Artikel-CREATE noch Ticket-UPDATE bei der
   Ausführung. Ein echter Schreibpilot benötigt einen eigenen konkreten Auftrag und die
   unabhängige lokale Freigabe. Keine Schreibprobe als angeblich folgenlosen Negativtest.

### Wenn Anmeldung oder Rechteprüfung scheitern

| Beobachtung | Zuerst prüfen |
| --- | --- |
| Anmeldung scheitert | Gültigkeit, Login/Passwort, Agentenportal-Zugang und vorgeschaltete Zugriffskontrolle |
| Anmeldung klappt, Liste liefert 403 | Ressourcenrechte einschließlich Zwischenebenen; Basis-/Objektregeln und Rollenzuordnung |
| Liste klappt, Zielobjekt fehlt oder 403 | erlaubtes Team/Klasse, konkrete Objektregeln; Listenrecht beweist kein Einzelrecht |
| Writer-Vorbereitung klappt, Notizanlage scheitert | Artikel-CREATE **und** Ticket-UPDATE/Elternprüfung; keine automatische Wiederholung |
| Neue Rolle scheint wirkungslos | erneute Anmeldung und effektive Gesamtheit aller Rollen; DENY-Regeln prüfen |

Bei einem unklaren Schreibresultat zuerst den tatsächlichen Zustand unabhängig lesen;
Pending-Sperren nicht löschen und keinen Ersatzplan als Retry verwenden.

## Quellen und Verifikationsstatus

Geprüft am 30.11.2026: offizielle KIX-18-Administrationshilfe zu
[Nutzern](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/nutzer.html),
[Rollen](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/rollen-berechtigungen.html),
[Berechtigungen](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/rollen-berechtigungen/berechtigungskonzept.html)
und [vorkonfigurierten Rollen](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/rollen-berechtigungen/uebersicht-vorkonfigurierter-rollen.html).
Auslieferungsdetails und Elternprüfung beziehen sich auf den in der
[API-Analyse](kix-api-analysis.md) dokumentierten Backend-Commit, nicht auf eine ungeprüfte
heutige Konfiguration jeder Start-/Pro-Installation. Dieser Leitfaden wurde gegen Quellen
und Implementierung geprüft; es wurden dafür keine echten Konten/Rollen angelegt oder geändert.

## Optionale CMDB-Strukturerkundung ab0.31

Die neuen Katalogwerkzeuge benötigen getrennt geprüfte READ-Ressourcenrechte für
`/system/cmdb/classes` und `/system/generalcatalog`. Der GeneralCatalog-Aufruf ist im
Client auf die zwei festen Statusklassen begrenzt; das ist keine serverseitige
Rechtebegrenzung des KIX-Kontos. Kein pauschales GeneralCatalog-Schreibrecht oder Adminprofil
vergeben. Schema-GETs verwenden weiterhin den belegten Definitionspfad; Attributwerte und
Writer haben eigene Profile. Katalogsicht beweist keine Asset-/Writer-Berechtigung.
Diese Anleitung nimmt keine Rollenänderungen vor. [Discovery und Prüfung](asset-discovery-and-validation.md).

## Einzelne Auswahlwerte ab0.33

Zusätzliche geprüfte READ-Rechte für `/system/generalcatalog/{itemId}` neben der
Sammlung sind nötig. Keine Writer-/Adminrechte auf GeneralCatalog vergeben. Lokale
Klassen-/Feld-/Katalogbindungen sind keine serverseitige Rollenbegrenzung des KIX-Kontos.
[Auswahlvertrag](asset-catalog-selections.md); keine Rollenänderung mit dieser Doku.
