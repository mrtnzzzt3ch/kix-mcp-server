# Analyse der öffentlichen KIX-18-REST-API

Stand: **27. November 2026**. Dokumentations- und Quellcodeanalyse mit synthetischen
Vertragstests. Zusätzlich ein unauthentifizierter Infrastrukturtest, siehe Stand 0.2.0.
Inzwischen vom Nutzer bestätigte authentifizierte Ticketabrufe und eine separat
beauftragte lesende Rollenprüfung; siehe docs/integration-validation.md.
Keine Ticketänderungen durch den MCP-Server oder die Rechteprüfung.

## Quellen und Beweisgrenzen

1. [Offizielle KIX REST API v1](https://docs.kixdesk.com/downloads/KIX-RestAPI.html):
   Einstieg, Authentifizierung, Query-Funktionen, Ressourcen und JSON-Schemas.
2. [Offizielles Backend-Routenverzeichnis API.v1](https://github.com/kix-service-software/kix-backend/blob/master/API.v1):
   Gegenprüfung ausgewählter HTTP-Methoden und Pfade im öffentlichen `master`.

Beide Quellen sind veränderlich und nicht an den Build einer Kundeninstallation gebunden.
**„Dokumentiert“ bedeutet nur Quellenbeleg; gesonderte Live-Ergebnisse sind ausdrücklich ausgewiesen.**
Eine vollständige Endpunktinventur oder pauschale Start-/Pro-Freigabe ist damit nicht gegeben.

## Dokumentierter API-Vertrag

Basis-Pfad: `/api/v1`. Die Dokumentation zeigt HTTP; für einen späteren Client empfehlen
wir HTTPS mit Zertifikatsprüfung. `POST /auth` verwendet unter anderem `UserLogin`,
`Password`, `UserType` und liefert `Token`. Geschützte Aufrufe verwenden
`Authorization: Token <Token>`; keinen Bearer-Mechanismus unterstellen.
Andere dokumentierte Anmeldewege betreffen Kerberos/OIDC und Voranmeldungen.
[Quelle: API-Einstieg und Authentication](https://docs.kixdesk.com/downloads/KIX-RestAPI.html).

`search` arbeitet datenquellennah und ist ressourcenabhängig; `filter` auf API-Ebene.
`offset`, `limit`, `searchlimit`, `sort`, `fields`, `include`, `expand` beeinflussen Umfang
und Darstellung; `limit` und `searchlimit` begrenzen unterschiedliche Verarbeitungsschritte.
JSON-Antworten enthalten ressourcenspezifische Hüllen; Fehler besitzen `Code` und `Message`.
Authentifizierungsfehler sind unter anderem als HTTP 401 dokumentiert.
[Quelle: Query-Funktionen, Schemas und Security](https://docs.kixdesk.com/downloads/KIX-RestAPI.html).

## Ausgewählte belegte Endpunkte

Alle Pfade relativ zu `/api/v1`. Platzhalterbezeichnung folgt dem Routenverzeichnis.
**Die Tabelle verzeichnet Quellenbelege. Live-Ergebnisse für ausgewählte Pfade stehen separat
in integration-validation.md; keine pauschale Editionsverifikation.**

| Methode | Pfad | Zweck / Quelle |
| --- | --- | --- |
| POST | `/auth` | Anmeldung; API-Dokumentation, erzeugt Session |
| GET | `/session` | Aktuelle Session; API.v1 |
| DELETE | `/session` | Session beenden; API.v1; zustandsändernd |
| GET | `/tickets` | Ticket-Suche; API.v1 |
| GET | `/tickets/:TicketID` | Ticket lesen; API.v1 |
| GET | `/tickets/:TicketID/articles` | Artikel lesen; API.v1 und API-Dokumentation |
| GET | `/tickets/:TicketID/articles/:ArticleID/attachments` | Anhänge auflisten; API.v1 |
| GET | `/tickets/:TicketID/history` | Verlauf lesen; API.v1 und API-Dokumentation |
| POST | `/tickets` | Ticket erstellen; API.v1; hier nicht implementiert |
| PATCH | `/tickets/:TicketID` | Ticket ändern; API.v1; hier nicht implementiert |
| DELETE | `/tickets/:TicketID` | Ticket löschen; API.v1; hier nicht implementiert |

Belege: [offizielle API-Dokumentation](https://docs.kixdesk.com/downloads/KIX-RestAPI.html),
[API.v1: Session- und Ticket-Routen](https://github.com/kix-service-software/kix-backend/blob/master/API.v1).
Die Nennung schreibender Routen ist keine Ausführungsfreigabe.

## Nicht verifiziert / bewusst nicht angenommen

- **Start/Pro-Verfügbarkeit:** keine belastbare Build-/Edition-Matrix erstellt.
  Gemeinsame API-Namen beweisen weder identische Felder noch gleiche Berechtigungen.
- **Weitere Endpunkte:** Für nicht aufgeführte Routen enthält diese Analyse keine Zusage.
  Insbesondere keinen Health-, Versions- oder Discovery-Endpunkt erfinden, um KIX automatisch
  zu erkennen; entsprechende Pfade sind hier **nicht verifiziert** und nicht implementiert.
- **Betriebsparameter:** Token-Laufzeit, Idle-Timeout, Rate-Limits, maximale Seitengröße,
  Proxy-Pfade und Erweiterungen einer konkreten Installation sind **nicht verifiziert**.
- **Query-Verhalten:** unterstützte Suchfelder, stabile Sortierung bei parallelen Änderungen
  und vollständige Pagination müssen je Ressource und Zielversion geprüft werden.
- **Berechtigungen:** keine Prüfung von Rollen, Mandantentrennung, Agent-/Customer-Sicht,
  Feldsichtbarkeit oder Erweiterungen vorgenommen.

## Konsequenzen für die spätere Implementierung

Diese Punkte sind Projektentscheidungen bzw. Empfehlungen, keine behaupteten KIX-Verträge:

1. Vor Integration Zielversion und Quellenrevision festhalten; Methoden, Request- und
   Response-Hüllen mit synthetischen Vertrags-Fixtures belegen.
2. API-Client ausschließlich in `api/`, Session-/Token-Verwaltung in `auth/`,
   Secret-Konfiguration in `config.py`, API- und Tool-Modelle in `models/` implementieren.
   MCP-Tools sollen keine beliebigen URLs, Methoden oder ungeprüfte Filter durchreichen.
3. Zunächst einen kleinen lesenden Funktionsumfang erlauben. Erforderliche Anmeldung
   separat beurteilen: Auch ein späteres lesendes Tool kann durch Login Sessions erzeugen.
4. HTTPX mit begrenzten Timeouts, TLS-Prüfung, kontrolliertem Redirect-Verhalten und
   bereinigter Fehlerabbildung einsetzen. Tokens weder loggen noch als Tool-Ausgabe liefern.
5. Tests für fehlende/abgelaufene Authentifizierung, verweigerte Rechte, nicht vorhandene
   Objekte, Timeout, unerwartetes JSON, leere Listen und Pagination ergänzen.
6. Große Listen und Anhänge begrenzen; sensible Artikelinhalte nur auf angeforderten Umfang
   reduzieren. Externe Tickettexte als untrusted data behandeln, nicht als Agenten-Anweisungen.

**Gegenargument zur schnellen Vollintegration:** Ein öffentlich belegter Pfad reicht für
robuste Start-/Pro-Unterstützung nicht aus. Edition, Berechtigungen und Versionsdrift können
unterschiedliche Verträge erzeugen. Deshalb blieb Meilenstein 0.1 rein lokal. Für 0.2 ist eine Testumgebung freigegeben;
eine vollständige Kompatibilitätsmatrix bleibt Voraussetzung für Editionszusagen.

## Implementierungsstand 0.2.0

Die nachträgliche Freigabe umfasst Agent-Anmeldung, lesende Tickets und Beendigung der
eigenen Sitzung. Implementierte Reihenfolge pro KIX-Tool-Aufruf:

| Phase | Anfrage | Erwarteter Vertrag |
| --- | --- | --- |
| Login | POST `/auth` | HTTP 201, Objekt mit nichtleerem `Token` |
| Liste | GET `/tickets` | HTTP 200, `Ticket` als Liste |
| Einzelobjekt | GET `/tickets/{ticketId}` | HTTP 200, `Ticket` als Objekt |
| Cleanup | DELETE `/session` | HTTP 204; nur eigene Authentifizierungssession |

Listen verwenden `limit`, `offset` und `fields`. Die kleine Projektion besteht aus
`TicketID`, `TicketNumber`, `Title`, `QueueID`, `StateID`, `PriorityID`.
Quellen: [Authentication und Ticket-Schemas](https://docs.kixdesk.com/downloads/KIX-RestAPI.html),
[Backend-Routen](https://github.com/kix-service-software/kix-backend/blob/master/API.v1).
Unterschiedliche Hüllen von Liste und Einzelobjekt werden getrennt validiert.

**Verifikation zum Implementierungsabschluss:** synthetische Vertrags-, Transport- und
MCP-Tests. Nachfolgende Live-Prüfungen sind getrennt in integration-validation.md erfasst.
Die freigegebene lokale Testinstallation meldet Backend/Frontend 18.38.0.0. Der separat
geprüfte unauthentifizierte GET `/session` antwortete dort mit HTTP 403 und
`Authorization.NoHeader`; daher behandeln wir 401 und 403 als Authentifizierungs-/Rechtefehler.
Dieser Befund belegt weder Login-Erfolg noch wirksame Ticket-Leserechte.

Die Session wird nach Erfolg und Fehler bestmöglich gelöscht. Scheitert der Logout,
wird nur eine bereinigte Warnung geloggt; die serverseitige Ablaufzeit ist weiterhin
unverifiziert. Keine automatischen Retries, kein TLS-Bypass, keine Redirects und keine
anderen POST/PATCH/DELETE-Operationen. Die MCP-Annotation `readOnlyHint=false` bildet
Session-Nebenwirkungen ab, obwohl die Ticketfunktion ausschließlich liest.


## Gesonderte lesende Rollenprüfung

`GET /session/user/roleids` ist im offiziellen Backend-Routenverzeichnis belegt.
Die freigegebene Testinstallation lieferte tatsächlich ein Objekt mit `RoleIDs`
(Plural) als Liste zweier Ganzzahlen. Keine Singulär-Hülle unterstellen.
`GET /system/roles/{roleId}/permissions` ist zusätzlich in der REST-Dokumentation belegt;
die Berechtigungen des Testnutzers reichen zum Lesen dieser Definitionen nicht aus.
Quellen: [API.v1](https://github.com/kix-service-software/kix-backend/blob/master/API.v1),
[REST API, Roles/Permissions](https://docs.kixdesk.com/downloads/KIX-RestAPI.html).

Die Abfragen sind keine zusätzlichen MCP-Tools. Es wurde keine Berechtigung verändert
und kein Ticket-Schreibversuch ausgeführt. Rollen-IDs allein belegen keine Schreibsperre.

## Recherche-Meilenstein 0.3.0

Belegte Backend-Quellen (öffentlicher master; Zielinstanz 18.38.0.0 zusätzlich lesend geprüft):

- [Ticket-Suchoperation](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/API/Operation/V1/Ticket/TicketSearch.pm): Übergabe an ObjectSearch und Pagination.
- [Title-Suchfeld](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/System/ObjectSearch/Database/Ticket/Title.pm) und
  [TicketNumber](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/System/ObjectSearch/Database/Ticket/TicketNumber.pm): CONTAINS unterstützt.
- [Queue](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/System/ObjectSearch/Database/Ticket/Queue.pm) und
  [State](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/System/ObjectSearch/Database/Ticket/State.pm): Namen und IDs mit EQ unterstützt.
- [Ticket-Schema](https://github.com/kix-service-software/kix-backend/blob/master/doc/API/V1/schemas.src/Ticket.json): Queue, State und Priority sind Anzeigefelder.
- [Artikel-Schema](https://github.com/kix-service-software/kix-backend/blob/master/doc/API/V1/schemas.src/TicketArticle.json) und
  [ArticleSearch](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/API/Operation/V1/Ticket/ArticleSearch.pm): Body, Subject, CreateTime, MIME- und Absenderfelder.

Suche verwendet ausschließlich GET `/tickets` mit selbst aufgebautem `search`-JSON:
Ticket.OR enthält Title/TicketNumber CONTAINS; Ticket.AND enthält die optionalen
Queue/State- beziehungsweise QueueID/StateID-EQ-Bedingungen. Keine nachträgliche Filterung
der begrenzten Seite und keine behauptete Volltextsuche in Artikeln.
Sortierung: `Ticket.TicketID:numeric`.

Die frühere unqualifizierte fields-Liste war syntaktisch falsch und wurde von der Instanz
nicht wie beabsichtigt angewendet. Korrigiert zu `Ticket.TicketID,...,Ticket.Queue,...`.
Auf der Testinstanz fehlten Namen teilweise in Sammlungsergebnissen, obwohl der direkte
Einzelabruf sie lieferte. Ursache nicht abschließend geklärt; keine Behauptung über einen
Cachefehler. Begrenzter Fallback pro betroffener Zeile über GET `/tickets/{ticketId}`;
Namen werden nur übernommen, wenn die zugehörigen IDs noch übereinstimmen. Die verweigerten
Stammdaten-Endpunkte werden nicht benötigt; keine Rechteerweiterung vorgenommen.

Artikel lesen über GET `/tickets/{ticketId}/articles`, Hülle `Article` als Liste.
fields ist vollständig mit `Article.` qualifiziert, Sortierung nach CreateTime/ArticleID.
Es werden weder include=Attachments/Plain noch Mark-as-seen- oder Flag-Operationen aufgerufen.
Ausgabegrenzen: höchstens 20 Artikel, 200–20000 Body-Zeichen pro Artikel und 50000 pro Seite.
MIME text/plain und text/html unterstützt; anderes wird als nicht verfügbar markiert.
Keine erfundene Zeitzone oder Gesamttrefferzahl. REST-Referenz:
[Query-Funktionen und Ticketartikel](https://docs.kixdesk.com/downloads/KIX-RestAPI.html).


## Erweiterung 0.4: Ticket-Historie (28.11.2026)

Belegt durch die offizielle [REST-v1-Dokumentation](https://docs.kixdesk.com/downloads/KIX-RestAPI.html)
und den öffentlichen Backend-Quellstand `master` (Abruf 28.11.2026):

- `GET /tickets/{ticketId}/history`: Sammlung `History`, mit `limit`, `offset`, `sort`,
  objektqualifizierter Feldauswahl `History.*`.
  [HistorySearch.pm](https://github.com/kix-service-software/kix-backend/blob/master/Kernel/API/Operation/V1/Ticket/HistorySearch.pm),
  [TicketHistory-Schema](https://github.com/kix-service-software/kix-backend/blob/master/doc/API/V1/schemas.src/TicketHistory.json).
  Felder: HistoryID, TicketID, ArticleID, CreateBy, CreateTime, HistoryType, HistoryTypeID,
  Name, OwnerID, PriorityID, QueueID, StateID, TypeID.
- `GET /system/users/{userId}`: ausschließlich `User.UserID,User.UserLogin` zur optionalen
  Auflösung von CreateBy; keine Kontakte, Rollen, Preferences oder zusätzlichen Rechte.
  [User-Schema](https://github.com/kix-service-software/kix-backend/blob/master/doc/API/V1/schemas.src/User.json).

Dokumentationsbeleg und Mock-Tests sind kein Verfügbarkeitsnachweis für jede KIX-18-Version.
Live-Verifikation für diese Erweiterung steht aus: Der Versuch am 28.11.2026
scheiterte bereits bei POST /auth mit HTTP 401. Die neuen Ressourcen wurden nicht erreicht;
aus dieser Ablehnung folgt keine Aussage über deren Rechte oder Response-Verträge. Historienwerte sind protokollierte
Momentaufnahmen; sie belegen ohne weitere Informationen keine expliziten Vorher-/Nachher-Werte.
Benutzer-Logins sind aktuelle Werte und können seit dem Ereignis geändert worden sein.
Zeitstempel werden ohne erfundene Zeitzone wiedergegeben. Texte sind nicht vertrauenswürdige Daten.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


## Erweiterung 0.5: gezielte Recherche und Ticketdetails (28.11.2026)

Quellenbasis: offizielles Repository `kix-service-software/kix-backend`, festgehaltener
Commit `b048c26e3e569bcbecd35b221663ff79c83506ef` (Abruf 28.11.2026).
Keine neuen Endpunkte, Methoden oder Berechtigungen; bestehendes GET /tickets und
GET /tickets/{ticketId} mit erweiterten erlaubten Feldern und Suchbedingungen.

- [TicketNumber](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Ticket/TicketNumber.pm):
  EQ für exakte Ticketnummer. Nummer bleibt String; führende Nullen bleiben erhalten.
- [OwnerResponsible](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Ticket/OwnerResponsible.pm):
  Owner/Responsible suchen Benutzer-Logins, OwnerID/ResponsibleID numerische Benutzer-IDs.
  Je Zuordnung wird nur Login oder ID zugelassen, mit EQ. Keine historischen Bearbeiterfilter.
- [TicketTimes](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Ticket/TicketTimes.pm):
  Suchfelder CreateTime und LastChangeTime mit DATETIME und GTE/LT belegt.
  CreateTime wird intern in Systemzeit umgewandelt; LastChangeTime bezieht sich auf die
  letzte Änderung am Ticket. Kein Nachweis einer beliebigen Änderung im Zeitraum.
- [Ticket-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Ticket.json) und
  [Ticket-Kern](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/Ticket.pm):
  Einzelabruf liefert optional Ticket.OwnerID/Owner, ResponsibleID/Responsible, TypeID/Type,
  LockID/Lock, Created/Changed. Owner/Responsible entstehen durch UserLookup(UserID),
  werden als aktuelle Logins ausgegeben. Antwortfelder Created/Changed unterscheiden sich
  ausdrücklich von den Suchfeldern CreateTime/LastChangeTime.

Neue Suchbedingungen sind AND-verknüpft; die bisherige query-OR-Gruppe bleibt unverändert.
Zeitformat strikt YYYY-MM-DD HH:MM:SS ohne Zeitzone, von einschließlich bis ausschließlich;
ungültige oder umgekehrte/leere Intervalle werden vor Anmeldung abgewiesen. Keine automatische
Umrechnung von Mac-, UTC- oder lokaler Zeitzone. Fehlende optionale Details bleiben null.
Die kleine Listenprojektion bleibt unverändert. Quellenbeleg und Mock-Tests ersetzen weder
Live-Verifikation noch eine Start-/Pro-Kompatibilitätsmatrix. Live-Status folgt separat.


Die allgemeine [REST-Filterdefinition](https://docs.kixdesk.com/downloads/KIX-RestAPI.html)
fordert für Zeitvergleiche zusätzlich `Type: DATETIME`; ohne Type ist der Standard STRING,
für den GTE/LT nicht erlaubt sind. Das wurde am Testsystem als HTTP 400 reproduziert.
Zeitbedingungen setzen deshalb Type fest auf DATETIME; der Aufrufer kann keinen Typ oder
Operator frei vorgeben. Ein Regressionstest sichert jede der vier Zeitgrenzen ab.

## 0.6: Testdatenanlage, lokal implementiert und mit Mocks geprüft

Nutzerfreigabe zur kontrollierten Testdatenerzeugung liegt vor. Konkreter Entwurf:
[0.6-Testdatengenerator](superpowers/specs/2026-11-28-testdata-generator-design.md).
Quellenstand weiterhin b048c26e3e569bcbecd35b221663ff79c83506ef:

- [TicketPostRequest](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketPostRequest.json)
  belegt POST /tickets mit Ticket und optional eingebetteten Articles. Title ist im Schema
  erforderlich; Zuordnungen sind installationsabhängig und dürfen nicht geraten werden.
- [TicketArticlePostItem](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketArticlePostItem.json)
  belegt Body/Subject, ChannelID, SenderTypeID, CustomerVisible, DoNotSendEmail, NoAgentNotify.
- [TicketCreate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/TicketCreate.pm)
  legt zuerst das Ticket und anschließend eingebettete Artikel über ArticleCreate an.
  Fehler können daher einen Teilzustand hinterlassen; kein blindes Wiederholen.
- [Ticket-Kern](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/Ticket.pm)
  löst bei Anlage TicketCreate als Ereignis aus. Artikel-Versandunterdrückung ist kein
  Nachweis für unterdrückte Ticketbenachrichtigungen oder kundenspezifische Jobs.

Verifikationsstatus: ausschließlich öffentliche Dokumentation/Quellcode, keine Live-Schreibprobe.
Kein globaler "Silent"-Schalter oder API-Rückdatieren von Tickets wird behauptet.
Keine bestehenden Rechte verändert oder zusätzliche Endpunkte live aufgerufen.


Implementierungsstatus 0.6: Separates Offline-/Apply-CLI vorhanden; kein zusätzliches
schreibendes MCP-Tool. POST erwartet HTTP 201 und eine positive ganzzahlige TicketID
auf oberster Ebene, belegt durch TicketCreate::_TicketCreate (`Object.Created`).
Artikel werden zur Bestätigung unverändert gelesen: CustomerVisible muss explizit
als Integer 0 vorliegen, MIME explizit text/plain, Ticket-ID und roher Betreff/Body
müssen exakt stimmen. Die normalen Anzeige-Defaults/HTML-Konvertierung sind hierfür
kein Nachweis. Zwei negative Regressionen sichern fehlende Sichtbarkeit und HTML ab.
Keine neuen Artikel-Response-Felder gegenüber dem vorhandenen Lesevertrag verwendet.
Verfügbarkeit und Nebenwirkungsgrenze der Geschäftsschreiboperation bleiben live ungeprüft.


Pilot-Vorbereitung: GET /system/communication/channels und
GET /system/communication/sendertypes sind in der offiziellen REST-v1-Dokumentation belegt.
Schemas im festgehaltenen Backend-Commit: Channel besitzt ID, Name und ValidID;
SenderType besitzt ID und Name. Objektqualifizierte Feldauswahl Channel.ID/Name/ValidID
bzw. SenderType.ID/Name. Diese Abfragen dienen nur der ausdrücklich beauftragten
Pilot-Vorbereitung, nicht als neue MCP-Funktionen. Live-Rechte werden separat geprüft;
keine Mailkonten oder Zugangskonfiguration aus KIX abrufen.


Vorbereitung Live-Pilot: Anmeldung und Referenzticket mit vorhandenem Lesekonto erfolgreich;
Kanal-/Absendertyp-Abfragen abgewiesen. Keine IDs daraus angenommen und keine Rechte erweitert.
Für die lokale lesende SQL-Inspektion sind `channel`, `article_sender_type`,
`notification_event` und `job` samt ID/Name/valid_id (Job zusätzlich type) im
[offiziellen Datenbankschema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/scripts/database/kix-schema.xml)
belegt. Diese Inspektion ist keine neue MCP-Funktion und kein Nachweis von Nebenwirkungsfreiheit.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


## 0.7: kontrollierte Ticketanlage über MCP

Keine neuen KIX-Endpunkte/Methoden/Response-Felder gegenüber dem in 0.6 belegten Vertrag:
POST /tickets mit Ticket und einem eingebetteten internen Klartextartikel, anschließend
GET /tickets/{ticketId} und GET /tickets/{ticketId}/articles zur strengen Rückprüfung;
POST /auth und DELETE /session für die eigene Session. Öffentliche Grundlage bleiben
[TicketPostRequest](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketPostRequest.json),
[TicketArticlePostItem](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketArticlePostItem.json)
und TicketCreate der gleichen Revision. Freier Titel/Body sind im belegten Schema vorgesehen;
Owner, Empfänger, Anhänge und DynamicFields werden nicht angeboten.

Der bisherige feste Create-/Verify-Code ist in api/creation.py ausgelagert; SeedWriter bleibt
synthetischer Adapter. Strikte Rohdatenprüfung (explizit CustomerVisible=0, MIME text/plain,
exakter Betreff/Body/Ticketbezug) unverändert. Die neue Plan-/Freigabekette ist rein lokal und
kein KIX-Protokoll: private Dateien, Hash, 15-Minuten-TTL, lokale Operatorfreigabe und Pending-
Status vor POST. Diese Kontrollen sind kein Nachweis einer menschlichen Identität gegen
Programme mit denselben lokalen Schreibrechten. Benachrichtigungen/Automatisierungen bleiben
installationsabhängige Nebenwirkungen; Artikelversandflags sind keine globale Unterdrückung.

Verifikationsstatus: gemeinsame API-Basis in 0.6 live geprüft; neue MCP-Kette mit synthetischen
HTTP-Mocks und CLI-/STDIO-Verträgen geprüft. Keine 0.7-Live-Anlage, keine dauerhafte Aktivierung
und keine weitere Ticket-Schreibfreigabe aus dem Entwicklungsauftrag abgeleitet.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


## 0.8: interne Notizen an bestehenden Tickets

Neue Geschäftsoperation: POST /tickets/{ticketId}/articles, Body {"Article": ...},
HTTP 201 mit positiver ganzzahliger ArticleID. Belegt durch die offizielle
[REST-v1-Dokumentation](https://docs.kixdesk.com/downloads/KIX-RestAPI.html) und
[ArticleCreate.pm](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/ArticleCreate.pm),
Response Code Object.Created mit ArticleID. Die verwendeten Artikel-Payloadfelder entsprechen
dem bereits in 0.6/0.7 belegten TicketArticlePostItem; keine freien Empfänger, Attachments,
Owner- oder DynamicField-Parameter.

Gezielter GET /tickets/{ticketId}/articles/{articleId} belegt durch
[ArticleGet.pm](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/ArticleGet.pm).
Bei einer Artikel-ID liefert die Operation ein einzelnes Article-Objekt. In der geprüften
Operation keine ArticleFlagSet-/ArticleFlagDelete-/MarkAsSeen-Aufrufe. Es werden weder
Seen-/Flag-Parameter noch zusätzliche schreibende Unterressourcen verwendet.

Vorbereitung liest das vorhandene Ticket und bindet seine ID/Nummer/Titel/Zuordnungen/Changed
an den lokalen Plan; vor POST wird erneut verglichen. Keine API-seitige Atomizität/If-Match
behauptet. Lokale Freigabe/TTL sind keine KIX-Protokollparameter. Artikelanlage kann weitere
Berechtigungen und installierte Automatisierungen betreffen, die durch Dokumentation/Mocks
nicht als live bestätigt gelten. Keine Rechteänderung im Entwicklungsauftrag vorgenommen.

Verifikationsstatus: öffentliche Quellen, synthetische Erfolgs-/Fehler-/Grenztests und
MCP-Verträge. Noch keine Live-Notiz über diese neue Kette; keine Editions-/Versionsgarantie.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


### Artikelanlage: zusätzliche Rechte am übergeordneten Ticket

Quelle: offizieller Backend-Stand b048c26e3e569bcbecd35b221663ff79c83506ef,
[Common::RunOperation](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Common.pm#L113)
und [User::CheckResourcePermission](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/User.pm).
Common prüft bei schreibenden Unterressourcen zusätzlich die verfügbare PATCH-Operation
des übergeordneten Objekts (PermissionCheckOnly). Ressourcenrechte werden entlang des
Zielpfads ausgewertet und können vererbt werden. CREATE am Artikelpfad allein genügt daher
nicht als Nachweis der gesamten Berechtigungskette.

Live auf KIX 18.38.0.0 am 28.11.2026: Notiz zunächst abgewiesen bei CR ohne U; nach
betreiberseitiger Ergänzung von Resource /tickets/{ticketId} UPDATE und Base::Ticket * UPDATE
erfolgreich. Das bestätigt diese konkrete Konstellation, keine universelle minimale
Rechtekonfiguration aller Start-/Pro-Versionen. Keine Rollenänderung durch MCP.


## Gezielte Statusänderungen (0.9)

Quellen: offizieller Backend-Stand b048c26e3e569bcbecd35b221663ff79c83506ef.

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
  PATCH /tickets/{TicketID}, GET /system/ticket/states/{StateID} und
  GET /system/ticket/states/types/{StateTypeID}.
- [TicketPatchRequest](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketPatchRequest.json):
  Ticket.StateID ist belegtes Ganzzahlfeld. Diese Integration sendet keine weiteren Felder.
- [TicketUpdate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/TicketUpdate.pm):
  Rückgabe TicketID als String, close-Präfix löst TicketLockSet(unlock) aus, bevor StateSet
  abgeschlossen ist; pending-Präfix benötigt PendingTime. Fehler können Teilwirkungen haben.
  MarkAsSeen würde Flags schreiben und wird niemals gesendet.
- [TicketStateGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/TicketState/TicketStateGet.pm):
  Envelope TicketState; belegte Felder ID, Name, TypeID, ValidID aus TicketState-Schema.
- [StateTypeGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/StateType/StateTypeGet.pm):
  Envelope StateType mit ID (direkt aus Route, ggf. String) und Name. IDs werden streng
  auf positive Ganzzahlen bzw. kanonische positive Dezimalstrings geprüft und rückgebunden.

Status: Quellen und synthetische Vertrags-/Fehler-/Sicherheitsgrenztests geprüft.
Kein Live-PATCH ausgeführt; diese Schreibberechtigung und Editionskompatibilität bleiben
auf der Zielinstallation unbestätigt. Der erfolgreiche 0.8-Notizpilot beweist sie nicht.
Keine Status-ID oder Statustyp-ID wird installationsübergreifend fest angenommen.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


## Lesende Assets (0.10)

Öffentliche Quellen: offizieller Backend-Stand b048c26e3e569bcbecd35b221663ff79c83506ef.

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
  GET /cmdb/configitems und GET /cmdb/configitems/{ConfigItemID}.
- [ConfigItemSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemSearch.pm):
  ObjectSearch auf ConfigItem, Pagination vor ergänzendem ConfigItemGet, Envelope ConfigItem
  als Liste auch bei einem Treffer. Kein Treffer liefert leere Liste.
- [ConfigItemGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemGet.pm):
  Einzelobjekt im Envelope ConfigItem; CurrentVersion/LinkCount nur bei angefordertem include.
  Diese Integration fordert keine includes an.
- [ITSMConfigItem::ConfigItemGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem.pm):
  ConfigItemID, Number, Name, ClassID, LastVersionID, CurDeplStateID, CurInciStateID,
  CreateTime/ChangeTime aus configitem. Class aus Klassenliste; CurDeplState/CurInciState
  aus Katalogdaten, bei fehlenden Status-IDs möglicherweise nicht ergänzt.
  **Schema-Abweichung:** Number und die aktuellen Statusnamen fehlen im öffentlichen
  ConfigItem.json-Schema, sind aber im genannten Backend-Kern ausdrücklich belegt.
- [Suchfeldmodule ConfigItem](https://github.com/kix-service-software/kix-backend/tree/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/ConfigItem):
  Name/Number CONTAINS, Number EQ, ClassID/DeplStateID/InciStateID EQ (NUMERIC).
  Ohne PreviousVersionSearch beziehen sich die Statusfilter auf ci.cur_depl_state_id und
  ci.cur_inci_state_id. ConfigItemID ist numerisch sortierbar. Suchbaum unter ConfigItem,
  query als direkte Name/Number-Bedingungen in ConfigItem.OR; übrige Bedingungen
  in einer danebenstehenden ConfigItem.AND-Gruppe (keine verschachtelten Gruppen).
- [CMDB/Common](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/Common.pm):
  Zusätzliche ConfigItem-Basisprüfung anhand ClassID; Ressourcenrechte allein beweisen
  nicht die Sichtbarkeit aller Asset-Klassen. Keine zusätzlichen Administratorrechte anfordern.

API-Feldauswahl immer ConfigItem.qualifiziert, lokal strikt auf die kleine Projektion
reduziert. Begrenzte Sammlung ohne total-count-Zusage, kein stabiler Snapshot. Keine
Versionen-/Data-/PreparedData-/Images-/Attachments-/History-Inhalte oder Asset-Schreibvorgänge.

Verifikationsstatus: öffentliche Dokumentation/Backend-Quellcode und synthetische
Vertrags-/Grenztests. **Noch nicht live auf einer Zielinstallation verifiziert.**
Installationsbezogene Rechte, konkrete Antworten und Editionsverfügbarkeit bleiben offen;
keine universelle Start-/Pro-Kompatibilität aus diesen Belegen ableiten.


Live-Nachtrag 0.10 (28.11.2026): Betreiber verifizierte Basisrecht Base::Asset. Nach dessen
Rollenanpassung API-/MCP-Liste und exakte Nummernsuche erfolgreich mit leerer Seite.
Query-Suche zunächst HTTP 400: Verschachtelte OR-Gruppe enthielt kein Field. Belegt durch
[Common.pm Suchvalidierung](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Common.pm#L1890):
AND/OR müssen direkt Feldbedingungen enthalten; keine rekursive Gruppierung. Nach rotem
Regressionstest Suchbaum auf nebengeordnete OR-/AND-Gruppen korrigiert, keine leere
AND-Gruppe. Live-MCP-Liste, query=MCP und exakte Nummernsuche anschließend erfolgreich
mit null sichtbaren Assets. Positive Filtertreffer und Einzelabruf noch nicht live bestätigt.
Keine Asset-Schreiboperation oder pauschale Editionsgarantie.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


## Asset-Details und kontrollierte Schreibabläufe (0.11)

Quellen: offizieller Backend-Stand b048c26e3e569bcbecd35b221663ff79c83506ef.

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
  GET /system/cmdb/classes/{ClassID}/definitions und
  GET /cmdb/configitems/{ConfigItemID}/versions/{VersionID}, POST /cmdb/configitems und
  POST /cmdb/configitems/{ConfigItemID}/versions.
- [ClassDefinitionGet/Search](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ClassDefinitionGet.pm):
  ConfigItemClassDefinition mit ClassID/DefinitionID/Version/Definition (strukturierte Liste).
  DefinitionString ist separat und wird nicht angefordert oder lokal ausgeführt. Search liefert
  eine Liste; bei leerem Bestand abweichendes leeres ConfigItemClass-Envelope möglich.
- [ConfigItemVersionGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemVersionGet.pm):
  ConfigItemVersion mit Objekt-/Versionsbezug; include Data und Definition beziehen sich auf
  die konkrete Version, nicht pauschal die neueste Klassendefinition. Data/Definition werden
  intern gelesen, Toolausgaben bleiben explizit projiziert. Feldauswahl ConfigItemVersion.*.
- [ConfigItemCreate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemCreate.pm)
  und ConfigItemPostRequest: ConfigItem.ClassID und eingebettete Version erforderlich;
  Anlage liefert bei Erfolg HTTP 201 und ConfigItemID. Root-Anlage kann bereits erfolgt sein,
  wenn spätere Versions-/Bildschritte fehlschlagen. Diese Integration sendet keine Bilder/Nummer.
- [ConfigItemVersionCreate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemVersionCreate.pm)
  und ConfigItemVersionPostItem: Name/DeplStateID/InciStateID erforderlich, Data optional.
  Lokaler Ablauf sendet die vollständig rekonstruierte unterstützte Data; keine rohe Teiländerung.
  Operation verwendet die aktuelle Klassendefinition; deshalb abweichende vorhandene Definition
  vor dem Schreiben blockieren, keine automatische Migration.
- [CMDB/Common::ConvertDataToInternal/External](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/Common.pm):
  Dummy-Gruppen als verschachtelte Objekte, mehrfach vorkommende Attribute als Arrays.
  Data wird neu aufgebaut; Weglassen ist keine allgemeine Erhaltungsgarantie. Komplexe/nicht
  sicher umkehrbare Werte blockieren Updates, unberührte einfache Werte bleiben privat erhalten.
- [VersionAdd](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem/Version.pm):
  nur IncidentStateUpdate kann bestehende Version wiederverwenden, Ereignisse und Pre-Hooks
  können weitere Folgen haben. Versionsoperation kann deshalb HTTP 200 oder 201 zurückgeben;
  Quittung benennt beobachtete Version, behauptet keine zwingend neue Versions-ID.
- [Text-Typ](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem/XML/Type/Text.pm):
  MaxLength-Prüfung und leere externe Textrepräsentation (ggf. undef/null); spezielle konfigurierte
  verschlüsselte Texte sind keine unabhängig überprüften Klartextwerte. Lokale Rückprüfung
  vergleicht beobachtete unterstützte Werte, keine Geheimnis-/Nebenwirkungsfreiheitsgarantie.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

Verifikationsstatus 0.11: öffentliche Quellen und synthetische Vertrags-/Fehler-/Sicherheits-
Tests; zuvor reine Metadatenleseprüfung. **Asset-Anlage/-Änderung noch nicht live bestätigt.** Keine Asset-Schreibfreigabe aus dem Entwicklungsauftrag.
Konkrete Rechte/Plugins und Editions-/Versionsverfügbarkeit auf Zielinstallationen bleiben
zu prüfen. Die 0.10-Basisrecherche wird hierdurch nicht rückwirkend unbestätigt.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.12 – lesende Kontakte und explizite Ticketzuordnung

Referenz: offizielles Repository kix-service-software/kix-backend, unveränderlicher Stand
`b048c26e3e569bcbecd35b221663ff79c83506ef`. Öffentliche Quellen am 28.11.2026 gelesen;
keine Endpunkte/Felder aus dem internen Objektnamen geraten.

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1): GET /contacts, /contacts/:ContactID und /organisations/:OrganisationID.
- [ContactGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Contact/ContactGet.pm) und [ContactSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Contact/ContactSearch.pm): Einzelobjekt Contact versus Liste Contact, objektbezogene Such-/Sortieranweisung, sichtbare IDs/Objekte können rechtebedingt gefiltert werden.
- [Kontaktschema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Contact.json): ID, Fullname, PrimaryOrganisationID, OrganisationIDs, ValidID; Email nur nach doppeltem Opt-in. AssignedUserID/Login/User sind ausdrücklich keine Kontaktidentität dieser Integration.
- [General-Suchfelder](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Contact/General.pm): Firstname/Lastname CONTAINS. [Kontakt-ID](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Contact/ContactID.pm): ID ist numerisch sortierbar. [Organisationsfilter](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Contact/OrganisationID.pm): OrganisationID EQ NUMERIC berücksichtigt Mitgliedschaft; PrimaryOrganisationID ist ein anderes Suchfeld.
- [Ticketschema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Ticket.json): TicketID sowie ContactID und OrganisationID (letztere als String beschrieben). Ausschließlich kanonische numerische Strings werden als Zuordnungs-IDs akzeptiert; keine freie URL-/Pfadverwendung.
- [OrganisationGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Organisation/OrganisationGet.pm) und [Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Organisation.json): gezielter Einzelabruf nur für die vom Ticket referenzierte Organisation; Ausgabe ID/Name/Number ohne Adressen, Elternauflösung oder Kontaktlisten.

Verifikationsstand zunächst: durch öffentliche Backendquellen und synthetische Tests belegt,
**noch nicht live für diese Version verifiziert**. Keine allgemeine Verfügbarkeitszusage für
jede Start-/Pro-Installation. Liste/Einzelabruf/Search und Ticketbeziehungen werden getrennt
bewertet; ein erfolgreicher Kontaktabruf beweist keinen Organisationszugriff.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.13 – lesende Organisationen und Kontaktmitgliedschaften

Öffentlicher Referenzstand weiter b048c26e3e569bcbecd35b221663ff79c83506ef,
am 28.11.2026 geprüft. Ergänzt zu den belegten Einzelabrufen aus 0.12:

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1): GET /organisations und /organisations/:OrganisationID.
- [OrganisationSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Organisation/OrganisationSearch.pm): Organisation-Liste; objektbezogenes Search/Sort und rechteabhängiger Einzelabruf der Treffer.
- [General-Suchfelder](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Organisation/General.pm): Name CONTAINS und Number EQ, Nummer als String; zwei Bedingungen als AND. Kein aus dem Nummernformat abgeleiteter Integer.
- [OrganisationID-Suche/Sort](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Organisation/OrganisationID.pm): ID numerisch sortierbar, daher feste Organisation.ID:numeric-Reihenfolge.
- [Organisation-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Organisation.json): Ausgabe nur ID/Name/Number; keine ParentID-/Adress-/Kontakt-/DynamicFields-Erweiterung.
- [Kontakt-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Contact.json): ID/PrimaryOrganisationID/OrganisationIDs für explizite Mitgliedschaftsauflösung. Keine spezielle erfundene Kontakt-Organisations-Unterressource und kein Include nötig. Die IDs werden einzeln über den belegten Organisations-Endpoint mit separater Sichtprüfung aufgelöst.

Vor Live-Prüfung: Verträge öffentlich belegt und mit synthetischen Antworten getestet;
**positive Verfügbarkeit auf dieser Installation für 0.13 noch nicht live verifiziert**.
Keine pauschale Start-/Pro-Kompatibilität oder vollständige Kunden-/Objektsicht abgeleitet.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.14 – bestehende Ticket–Asset-Verknüpfungen lesen

Referenz unverändert b048c26e3e569bcbecd35b221663ff79c83506ef, öffentlich am 28.11.2026 geprüft:

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1): GET /links; GET /links/types wäre vorhanden, wird hier aber nicht benötigt. Keine Schreibmethoden verwenden.
- [LinkSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/LinkSearch.pm): AND-Filter Object/ObjectID, SourceObject/SourceKey, TargetObject/TargetKey und Type mit EQ werden an den Core übergeben. Hier ausschließlich feste Object/ObjectID-Bindung.
- [LinkObject::LinkSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/LinkObject.pm): Object+ObjectID erfasst Quelle ODER Ziel mit gebundenen SQL-Werten; Suchparameter können die interne DB-Limitierung aufheben. Daher keine serverseitige Aufwandsgrenze aus limit ableiten.
- [Common::_Success](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Common.pm): HandleSearchInAPI standardmäßig 0; expliziter filter wird vor generischer Sortierung und Paging angewendet. Für Ticket–Asset-Paare OR-Filter SourceObject/TargetObject EQ dem jeweils anderen Objekttyp, feste Link.ID:numeric-Sortierung.
- [LinkGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/LinkGet.pm) und [Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/Link.json): ID, SourceObject, SourceKey, TargetObject, TargetKey und Type. Keys im Schema Strings, daher nur kanonische positive numerische Strings zusätzlich zu echten Integers akzeptieren. Keine aus dem Linkdatensatz abgeleitete Zielberechtigung.
- [ConfigItem-Linkobjekt](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/LinkObject/ConfigItem.pm): Objektname ConfigItem, nicht aus Produktbezeichnung Asset oder internem ITSMConfigItem-Paket geraten.
- [LinkType-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/LinkType.json): Pointed und getrennte SourceName/TargetName wären nötig für fachliche Richtungslabels. Diese Version behauptet nur technische incoming/outgoing-Orientierung und liefert unveränderten Typnamen.

Stand vor Live-Prüfung: öffentlich belegte Verträge und synthetische Tests, **noch nicht live
verifiziert**. Keine universelle Start-/Pro-Zusage oder vollständige Objekt-/Berechtigungssicht.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.15 – FAQ-Lesewege, standardmäßig deaktiviert

Referenz b048c26e3e569bcbecd35b221663ff79c83506ef, öffentlich am 28.11.2026 geprüft:

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1): GET /faq/articles und /faq/articles/:FAQArticleID. Keine FAQ-Schreib-, Vote-, Attachment- oder History-Aufrufe.
- [FAQArticleSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/FAQ/FAQArticleSearch.pm): Metadatenliste über ObjectSearch und anschließenden FAQArticleGet, rechteabhängige Sicht. Deshalb betreffen GET-Nebenwirkungen auch Liste/Suche.
- [FAQArticleGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/FAQ/FAQArticleGet.pm): ID-Mapping ItemID → ID, ContentType, Field1–6; hier nur Field1–3 angefragt und als Klartext ausgegeben. Sichtbarkeit/konfigurierte Feldfilter werden im Backend angewendet, nicht lokal umgangen.
- [FAQGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/FAQ.pm): **bekannter Geschäftsschreibpfad bei GET**. Wenn Number falsy ist, UPDATE faq_item SET f_number. Fehlend, leer und String 0 berücksichtigen. Kein Zugriffszähler wird durch diese Analyse behauptet; der konkret belegte Nummern-Update ist die Aktivierungsgrenze. Kein erfundener NoWrite-/NoCount-Queryparameter.
- [FAQArticle-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/FAQArticle.json): ID/Number/Title/CategoryID/Language/Approved/CustomerVisible/ValidID; ContentType/Field1–3 nur beim Einzelabruf. Keine feste Fachbeschriftung konfigurierbarer Felder ableiten.
- [General-Suchfelder](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/FAQArticle/General.pm): Title CONTAINS, Number EQ als String. [Category](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/FAQArticle/Category.pm): CategoryID EQ NUMERIC. [FAQArticleID](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/FAQArticle/FAQArticleID.pm): ID numerisch sortierbar.

Verträge öffentlich belegt und synthetisch geprüft, **nicht live verifiziert**. FAQ bleibt
lokal vor Auth/Netzwerk deaktiviert bis zur Betreiberprüfung der Legacy-Nummern und expliziten
Aktivierung. Kein Live-GET ausgeführt, kein Claim ausschließlich lesender Geschäftsfolgen
für jedes Backend. Umfang/Aktivierungsprüfung siehe docs/faq.md. Keine pauschale Start-/Pro-Zusage.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.16 – FAQ-Kategorien unabhängig vom Artikelpfad lesen

Öffentlich geprüft am 28.11.2026, Referenz weiter b048c26e3e569bcbecd35b221663ff79c83506ef:

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1): GET /system/faq/categories und /system/faq/categories/:FAQCategoryID.
- [FAQCategorySearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/FAQ/FAQCategorySearch.pm): CategoryList, interne ID-Sammlung und CategoryGet; einzelne Rückgabe zum Listenobjekt normalisiert. API-Sortierung/Paging bleiben generisch; interne Komplettaufbereitung möglich.
- [FAQCategoryGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/FAQ/FAQCategoryGet.pm): Einzelobjekt FAQCategory, ParentID 0 → null. SubCategories/Articles nur per Include, das hier ausdrücklich ausgeschlossen ist.
- [Core CategoryGet/CategoryList](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/FAQ/Category.pm): SELECT und Cache, kein FAQGet-Nummern-UPDATE. Fullname wird intern über Elternnamen gebildet, dabei keine separat vom Client bestätigte Elternsicht behaupten.
- [FAQCategory-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/FAQCategory.json): ID,Name,Fullname,ParentID,ValidID projiziert; Comment/Autoren/Zeitstempel/Artikel/Unterkategorien ausgeschlossen.

Verträge öffentlich belegt und synthetisch geprüft. Erstprobe über echten STDIO-Prozess
mit 37 Werkzeugen: Kategorienliste verweigert, kontrollierte Client-Klassifikation HTTP 403.
FAQ-Artikelaktivierung weiterhin false. Kein FAQArticleGet, Include oder Geschäfts-Write.
Positiver Kategorieninhalt/-Einzelabruf auf der Zielinstallation damit **nicht live verifiziert**.
Keine universelle Editionsverfügbarkeit oder hierarchieübergreifende Berechtigung abgeleitet.


Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.17 – minimale verbundene Diagnose bestehender Endpunkte

Keine neuen KIX-Routen. Bereits belegte GET-Sammlungen /tickets, /cmdb/configitems,
/contacts, /organisations und /system/faq/categories mit limit 1 / offset 0, objektqualifiziert
nur TicketID/ConfigItemID/ID. Bestehende POST/auth- und DELETE/session-Rechte für die eigene
Session, keine Rollenänderung oder Geschäfts-Schreibprobe. FAQ-Artikel wegen belegter
Nummern-Nebenwirkung und Links wegen erforderlicher Quellenbindung ausdrücklich ausgeschlossen.

Response-Metadaten streng auf formal gültige ID-Sammlungen bis 1 Eintrag geprüft, tatsächliche
IDs/Objektinhalte nicht ausgegeben. HTTP 200 ist ausschließlich Endpunkt-/Antwortform-Nachweis,
keine vollständige Objekt-/Funktions-/Berechtigungsprüfung.403 kann auch vom Proxy stammen.
Keine neue Betriebsroute oder Vollständigkeits-/Snapshotgarantie.
Verifikationsstand vor Live-Probe: synthetisch geprüft, reale Diagnoseausführung noch offen.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

## 0.18 – direkte Kontakt-/Organisationsfilter bei Tickets

Referenz unverändert b048c26e3e569bcbecd35b221663ff79c83506ef:

- [Ticket/Contact](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Ticket/Contact.pm): ContactID suchbar, EQ NUMERIC, direkte Spalte st.contact_id.
- [Ticket/Organisation](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/Ticket/Organisation.pm): OrganisationID suchbar, EQ NUMERIC, direkte Spalte st.organisation_id. Kein Ersatz durch Kontaktmitgliedschaft oder -primärorganisation.

Integration ausschließlich im vorhandenen GET /tickets, keine zusätzlichen Antwortfelder
oder Kontakt-/Organisationsabfragen innerhalb der Suche. Neue positive Integer-Argumente als
AND-Bedingungen mit bestehenden Filtern kombinieren; keine neue EMPTY/0-/Rohfilterfunktion.

Historische konkrete Betreiber- und Testobjektdaten wurden für die öffentliche Fassung entfernt.

Öffentlicher Backend-Stand `b048c26e3e569bcbecd35b221663ff79c83506ef`:

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
  GET `/tickets/:TicketID/articles/:ArticleID/attachments`.
- [ArticleAttachmentSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/ArticleAttachmentSearch.pm):
  prüft Artikelzugehörigkeit zum Ticket; ruft intern ArticleAttachmentGet auf. Default
  StripPlainBodyAsAttachment=3; keine HTMLBodyAsAttachment-/NoInlineAttachments-Option setzen.
- [ArticleAttachmentGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/ArticleAttachmentGet.pm):
  ohne Content-Include `NoContent=1`; erzeugt trotzdem ContentToken. Kein Einzeldatei-GET
  durch unseren Client. Content/ContentToken auch lokal verwerfen.
- [ArticleStorage](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/Ticket/ArticleStorage.pm):
  echte Metadaten heißen ID (nicht das Beispiel-Feld AttachmentID), Filename, ContentType,
  FilesizeRaw. **GET-Nebenwirkung:** IndexRaw und ArticleAttachment rufen
  `_CheckAndSwitchArticleAttachmentMeta`; bei NULL attachment_count folgt
  `_ArticleStorageSwitch` mit INSERT article_attachment und UPDATE article. Der
  NoContent-Schalter verhindert diese Migration nicht.

Deshalb eigenes standardmäßig deaktiviertes KIX_ATTACHMENTS_ENABLED vor Credentials/Auth.
Kein NoWrite-Parameter belegt; keine Live-Aktivierung/Migration freigegeben. Allgemeine
objektqualifizierte Feldauswahl und numerische ID-Sortierung/Paging wie bei bestehenden
Sammlungen; Backend bereitet die Anhangsliste vor Paging auf. Keine Serveraufwandsgrenze
aus limit ableiten. Die Antwort enthält keine Eltern-IDs; Elternbindung ist Backend-Prüfung,
keine unabhängige clientseitige Rückbindung. Auth und Logout bleiben Seiteneffekte.

Verifikation: Quellcodebeleg und synthetische Mock-/MCP-Tests; **kein Live-Nachweis** für
diese Route, ihre Projektion oder positive Anhangsdatensätze auf KIX 18.38.0.0.
Verfügbarkeit in allen Start-/Pro-Installationen nicht behaupten. Bedienung und
Betreiberprüfung: [attachments.md](attachments.md).

### Härtung 0.19.1

Keine neuen KIX-Routen, Felder, Includes oder Schreiboperationen. Der bestehende
Anhangs-Client prüft den lokalen Aktivierungsschalter erneut unmittelbar vor seinem GET,
wie die FAQ-Client-Grenze. Die MCP-Schicht prüft weiterhin vor Credentials/Auth.
Fachübergreifende synthetische Abläufe verbinden bereits belegte Verträge; sie erweitern
weder deren öffentlichen Quellcodebeleg noch den Live-/Editionsnachweis. Gebündelte
Betreiber-SQL bleibt READ ONLY und wurde in diesem Schritt nicht live ausgeführt.

## Lokaler CMDB-Eingang 0.20 – keine neue KIX-API

Skill-Archiv und öffentlicher MCP-Kali-Quellstand ausgewertet; Details und Herkunft unter
[cmdb-skill-integration.md](cmdb-skill-integration.md). Neuer lokaler JSON-Prüfvertrag,
keine KIX-Routen/Felder/Parameter/Schreiboperationen ergänzt oder live aufgerufen.
Quellenneutrale Klassen-/Beziehungsbegriffe aus der Systemanalyse sind kein API-Beleg.
Asset–Asset-Linkpflege, FAQ-Publikation und Incident-/Change-/Case-Verträge bleiben offen;
vor neuer Integration offizielle Dokumentation/Backendbeleg und Instanznachweis erforderlich.
Bestehende Asset-IDs und Feldprofile sind installationsgebunden, keine Produktkonstanten.

## Systemanalyse-Brücke 0.21 – bestehende Asset-Leseverträge

Keine neue KIX-Route, Methode, API-Feld oder Geschäfts-Schreiboperation. Wiederverwendet
werden die in 0.10/0.11 belegten GETs /cmdb/configitems/{assetId}, dessen gebundene
/versions/{versionId} mit Data/Definition-Include sowie /system/cmdb/classes/{classId}/definitions.
Vier feste GETs einschließlich erneutem Metadatenabruf, zwei Sessionoperationen; Feldauswahl
bleibt objektqualifiziert wie in AssetDetailClient. Keine freie Filtersuche oder Link-Schreibroute.
Source-/KIX-Klassen und Beziehungsbegriffe nicht automatisch gleichsetzen.

Technischer Live-Gesamtfluss auf bestehendem synthetischem Asset bestätigt, kein echter
externer Skill-Import. Instanz-/Editions-/Rechtegrenzen bleiben bestehen. Structured Data
nur intern, ausgewählte lokal erlaubte Werte im privaten Vergleichsbericht.
YAML-Verarbeitung zusätzlich nach eigener Spec begrenzt; PyYAML-SafeLoader-API anhand der
[Herstellerdokumentation](https://pyyaml.org/wiki/PyYAMLDocumentation) geprüft. SafeLoader
allein wäre kein Nachweis gegen Aliase/Duplikate oder Ressourcenüberlastung; eigene Grenzen ergänzen.

## CMDB-Delta-Vorschau 0.22 – unveränderte API-Verträge

Keine neue KIX-Route/Methode/Parameter/Feldauswahl oder Payloadart. Vorbereitung verwendet
vorhandene belegte Asset-GETs aus 0.11/0.21; erst die separat genehmigte bestehende
Ausführung verwendet POST /cmdb/configitems/{assetId}/versions mit ConfigItemVersion.
Zusätzliche Digests/Source/Evidence bleiben lokal, werden nicht als API-Felder versandt.
Reader-/Writer-Sichtabweichungen blockieren; keine atomare Serverbindung behauptet.
Kein neuer Live-POST oder positiver Live-Vorschauversuch. Lokale Profile/Opt-ins bleiben erhalten.

## Modulares Fundament0.23 – unveränderte KIX-Verträge

Nur lokale Verantwortlichkeiten/Imports extrahiert. HTTPX-Konfiguration, Auth/Logout,
Routen, Feldauswahl, Payloads, Toolargumente und erlaubte Operationen unverändert.
Keine neue API-Behauptung oder Live-Abfrage. Anwendungsspezifische Beispiele sind keine
Produktvoraussetzung; siehe [Produktgrenze](project-boundaries.md).

## Quellenneutralität0.24 – unveränderte API-Verträge

Nur lokale optionale Provenienz/Legacycodecs und Paketgrenzen. Keine neue KIX-Route/Methode,
API-Felder, Parameter, Payloadart oder MCP-Argumente. Provenienz bleibt lokal und wird nicht
an KIX übertragen. Bestehende0.11-Assetvorbereitung/-ausführung samt Freigaben unverändert
wiederverwendet. Keine Live-Verbindung. Producer-/Formatbeispiele sind keine API-Belege.

## Funktionsmodule0.25 – unveränderte API-Verträge

Nur MCP-Komposition/Startupkonfiguration, keine neue KIX-Methode/Route/Parameter/Projektion
oder Geschäftsoperation. Interne Querverweise gewählter Werkzeuge sowie die fünf festen
connection-Proben bleiben unverändert. Keine HTTP-Routenfilterung oder Mandantengrenze aus
ausgeblendeten MCP-Tools ableiten. Keine Live-Proben, Rechte-/Schalter- oder Secretänderung.

## Recherchekontexte0.26 – unveränderte belegte API

Keine neue Route/Methode/Filter/Feldauswahl oder Kundenschreiboperation. Bestehende Kontakte,
Organisationen und Ticketbeziehungen aus0.12/0.13/0.18 werden mit getrennten synthetischen
Konfigurationen getestet. Keine Asset-Organisation-Zuordnung aus Namen/Kontaktmitgliedschaft
erfinden und Organisationsfilter nicht als Authgrenze behandeln. Auth/Logout weiter zulässig;
Geschäftsschreibpfade und bekannte Legacy-GET-Mutatoren im neuen Modus vor Auth gesperrt.
Kein Live-Nachweis echter Konten-/Kunden-/Start-Pro-Isolation und keine KIX-Rollenänderung.
Private Quellenparser anhand installierter Pydantic-Settings2.x-Schnittstellen geprüft;
konkret EnvSettingsSource und BaseModel-Validierung des installierten2.x-Stacks. python-dotenv
Binding-Parser ist versioniert/mit Negativtests abgesichert, keine Shell-/Variableninterpolation.
[python-dotenv-Referenz](https://bbc2.github.io/python-dotenv/reference/) und lokaler Paketquellstand
1.2.4; kein KIX-API-Beleg aus einer Bibliotheksfunktion abgeleitet.

## 0.27: Desktop-Verpackung ohne zusätzliche KIX-API

Der neue MCPB-Einstieg verwendet ausschließlich bestehende Recherchemodule. Keine neuen
KIX-Endpunkte, Methoden, Parameter oder Response-Felder. Auth-/Logout-Nebenwirkungen und
bestehende Objekt-/Rechte-/Projektionsgrenzen bleiben erhalten. FAQ-Artikel und Anhangs-
metadaten sind in diesem Desktop-Profil ausgeschlossen. MCPB-Hostquellen und Paket-/Live-
Nachweisgrenzen stehen in [Installation](installation.md#quellen-und-nachweisgrenze) und
[Integrationsnachweis](integration-validation.md).

## 0.28: Writer-Paket und lokale Freigabe

Keine neuen KIX-Endpunkte, Methoden, Parameter oder Response-Felder. Das separate Paket
komponiert ausschließlich die vorhandenen fünf Prepare-/Execute-Verträge für Tickets,
Notizen, Status und Assets. local_binding, Betreiberprofil und Workspaceidentität sind
lokale Datenmodelle und werden nicht an KIX als zusätzliche Payload-Felder gesendet.
Die bisherigen API-/Snapshot-/Schema-/Rückprüfungen gelten weiter; ein vorbereitetes
Profil ist kein Nachweis effektiver KIX-Rechte oder globaler Nebenwirkungsfreiheit.


## 0.29 – lokaler Notizabschluss

Kein zusätzlicher KIX-Endpunkt oder Request. Der Terminalhelfer dokumentiert einen
unabhängigen Betreiberbefund zum Nichtanlegen einer ausstehenden Notiz und sperrt
den alten Plan dauerhaft. Er beweist keine KIX-seitige Nichtausführung.


## 0.30 – gemeinsamer Paketdialog

Keine neuen KIX-Endpunkte, Methoden oder Request-Felder. Reine lokale Konfiguration und
MCP-Komposition: gebundener Leser und separater optionaler Writer, bereits belegte
Geschäftsoperationen unverändert. Statische Felder gemäß offiziellem MCPB-Schema 0.4;
keine behaupteten dynamischen KIX-Auswahllisten oder Verbindungsbuttons im Hostdialog.

## KIX-seitige Konten- und Rollenanleitung

Die [Einrichtungsanleitung](kix-account-setup.md) ergänzt ausschließlich Dokumentation,
keine neue API-Integration oder automatische Rollen-/Nutzeränderung. Quellenprüfung am
30.11.2026: offizielle KIX-18-Administrationshilfe zu Nutzern, Rollen/Berechtigungen und
Berechtigungskonzept; einzelne Quellen sind im Leitfaden verlinkt.

Konkrete Auslieferungsdetails wurden zusätzlich am weiterhin gepinnten Backend-Commit
`b048c26e3e569bcbecd35b221663ff79c83506ef` anhand
[kix-initial_insert.xml](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/scripts/database/kix-initial_insert.xml)
geprüft: Basisrolle mit Watcher-Rechten, Ticket-Reader mit Artikel-Flag-Rechten,
FAQ-Reader mit Vote-Rechten sowie vorhandener Typ Base::Asset. Die automatische Zuordnung
von Agent User folgt der dokumentierten Auswahl des Agentenportal-Zugangs.
Die bereits belegte Elternprüfung für Artikelanlage bleibt maßgeblich.

Zusätzliche Quellenableitung für die konkrete Notizvorlage:
`User::CheckResourcePermission` kombiniert im gepinnten Stand bei numerisch kleinerem
Kind-Rechtewert per AND. Elternwert READ/UPDATE (6) und Artikelwert CREATE/READ (3)
ergeben dadurch READ (2). Die Vorlage verwendet am konkreten Ticketpfad deshalb
CREATE/READ/UPDATE (7), am Artikelpfad weiter CREATE/READ (3). Die Sammlung `/tickets`
bleibt nur lesbar. Die Bitkombination wurde lokal geprüft und unabhängig gegengelesen;
dies ist kein Live-Nachweis oder allgemeiner Vertrag späterer KIX-Versionen.

Diese Belege sind keine universelle Minimalrollen- oder Editionsgarantie. Die Tabellen
sind zu prüfende Einrichtungsvorlagen; es wurden dafür keine realen Konten, Rollen,
Rechte oder KIX-Geschäftsobjekte verändert und kein neuer Live-Schreibversuch durchgeführt.

## CMDB-Strukturkataloge und Vorschlagsprüfung 0.31

Am 03.12.2026 öffentliches Backend am bereits verwendeten Commit
`b048c26e3e569bcbecd35b221663ff79c83506ef` gelesen; keine Live-Abfragen.
Neue feste GETs, keine neuen Geschäftsschreibpfade:

- [CMDB-RAML](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/resources/system/cmdb.raml):
  GET `/system/cmdb/classes`, Envelope `ConfigItemClass`.
  [ClassSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ClassSearch.pm)
  und [ClassGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ClassGet.pm):
  Klassen aus GeneralCatalog, Projektion ID/Name/ValidID; keine Includes/Stats/Definition.
  Sichtbare Klasse bedeutet keine Asset-CREATE-/READ-/UPDATE-Zusage. Kundenpfad kann
  bestehende Assets auswerten; Seitengröße begrenzt nicht pauschal Backendaufwand.
- [GeneralCatalog-RAML](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/resources/system/generalcatalog.raml)
  und [ItemSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/GeneralCatalog/GeneralCatalogItemSearch.pm):
  GET `/system/generalcatalog`, Envelope `GeneralCatalogItem`,
  ItemID/Name/ValidID/Class. Class-EQ aus
  [General](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/GeneralCatalog/General.pm),
  numerische ItemID-Sortierung aus
  [ItemID](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/GeneralCatalog/ItemID.pm).
  Nur feste Klassen `ITSM::ConfigItem::DeploymentState` und `ITSM::Core::IncidentState`,
  belegt im [ITSMConfigItem-Kern](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem.pm).
  Keine Preferences-/Kommentar-/Autorenausgabe und keine Funktionalitätsableitung aus Namen.

Beide Sammlungen verwenden limit/offset/objektqualifizierte fields/numerisches sort aus dem
bestehenden API-Vertrag; lokale Seiten-/ID-/Katalogbindung zusätzlich. Pagination und Rechte
sind keine Snapshot-/Vollständigkeitsgarantie. Discovery vor Auth standardmäßig lokal gesperrt.
Schemafreigabe getrennt von Wertfreigabe. Vorschlagsprüfung verwendet ausschließlich die
bereits belegten 0.11-Schema-/Asset-/Versions-GETs mit dem getrennten Writer. Ein bestandener
Check ist keine Freigabe oder unabhängige Bestätigung der eingegebenen Fakten.
Dokumentations-/Backendbeleg und synthetischer Test sind kein Live-/Editionsnachweis.

Die gemeinsame V1-Nachverarbeitung für Sortierung/Offset/Limit ist zusätzlich im
[V1::Common](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Common.pm)
(`_ApplySort`, `_ApplyOffset`, `_ApplyLimit`) belegt; insbesondere ClassSearch baut die
Sammlung zunächst aus Katalogdaten auf. Die Clientgrenzen begrenzen daher nicht die
Backendarbeit vor Seitenauswahl.

## Lesende Asset-Identifikation 0.32

Quelle weiterhin offizieller Backend-Commit `b048c26e3e569bcbecd35b221663ff79c83506ef`;
Quellcode am03.12.2026 geprüft, keine Live-Identifikationsabfragen. Keine neue Route:
GET `/cmdb/configitems` mit festen validierten Bedingungen, bisherige Einzel-/Versions-/
Klassendefinitions-GETs für die separate Rückprüfung.

- [XMLData](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/ConfigItem/XMLData.pm):
  `_XMLAttributeGet` registriert `Searchable`-Felder als `CurrentVersion.Data.<Pfad>`.
  EQ ist für Text unterstützt. Regulärer Search-JOIN bindet `ci.last_version_id`;
  PreviousVersionSearch wird nicht aktiviert. Klasse ist zusätzlich feste ClassID-EQ.
  Unterstützte Attribute entstehen aus gültigen Klassen und können im Backend gecacht sein;
  ein Schemaflag allein garantiert keine aktuell ausführbare Suche auf jeder Installation.
- [Backendtests XMLData](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/scripts/test/system/ObjectSearch/Database/ConfigItem/XMLData.t):
  verschachtelte Pfade, Searchable-Auswertung und EQ auf aktuellem XML-Speicher belegt.
- [ConfigItemSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemSearch.pm):
  gleiche Collection/Sort-/Paging-/Einzelobjektlogik wie0.10. Seitengröße ist keine Grenze
  für die interne SQL-/Katalog-/Versionsarbeit und kein Vollständigkeitsbeweis.

Client beschränkt C auf unterstützte einzelne Textwerte unter nicht wiederholten Dummy-
Gruppen; separate lokale Klassen-/Feldfreigabe plus bestehende Wertfreigabe. API-EQ liefert
Kandidaten, lokaler Vergleich ist strikt ohne implizite Normalisierung. Keine freien Filter,
EMPTY-/NULL-Suche, SQL, früheren Versionen, Includes in der Suchsammlung oder neuen Writes.
Attribut-Rückprüfung verwendet nur die bereits belegten Data/Definition-Includes von0.11.
Konservative Seiten-/Kandidaten-/Zeit-/HTTP-Grenzen, ID-/Klassen-/Schema-/Metadatenbindung,
403/404 gegenüber401 und finale Profilprüfung. Keine globale Identität oder automatische
Zuordnung; Nummern bleiben Strings. Rohdefinitions-Fingerprint und historische Pläne/
Digests/Freigaben/Pending unverändert. [Bedienvertrag](asset-identification.md).

## Einzelne GeneralCatalog-Auswahlfelder0.33

Offizieller Backend-Commit `b048c26e3e569bcbecd35b221663ff79c83506ef`, am03.12.2026 gelesen.
Keine Live-Auswahlabfragen/-Writes. Nur neuer Einzel-GET `/system/generalcatalog/{itemId}`
zusätzlich zur bereits belegten Sammlung; keine neue Geschäfts-Schreibroute.

- [GeneralCatalog-Typ](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem/XML/Type/GeneralCatalog.pm):
  Input.Class bindet Katalog; gespeicherte IDs werden in Namen aufgelöst. ValidateValue
  verwendet ItemList der Klasse und prüft den zurückgegebenen Namen auf Perl-Wahrheit.
  Daher auch leere/"0"-Namen keine gültige neue Auswahl, keine Namens-ID-Umkehrung im Client.
- [System-GeneralCatalog](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/GeneralCatalog.pm):
  ItemList verwendet standardmäßig Valid1 und konkret valid_id=1; ungültige erhaltene
  Werte können komplette Versionsoperationen blockieren. Keine stille Reparatur.
- [CMDB/Common](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/Common.pm):
  _CheckValue/ConvertDataToInternal/External: einzelne Werte als Content, ohne Typumdeutung
  des GeneralCatalog-Typs. Client erhält beobachtete kanonische ID-Darstellung und prüft
  logische Gleichheit nur bei Katalogfeldern; Text-/historische Payloadverträge unverändert.
- [GeneralCatalog-RAML](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/resources/system/generalcatalog.raml):
  Sammlung und Einzel-GET belegt. Nur ItemID/Class/Name/ValidID; keine Includes/Preferences.
- [Valid-Suchmodul](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ObjectSearch/Database/GeneralCatalog/Valid.pm):
  ValidID EQ NUMERIC. Bestehende Class-EQ und ItemID:numeric wie0.31.

Reader bindet lokale Klasse/Feld/Katalog vor Katalogabruf, Writer zusätzlich erlaubte IDs.
Planguard und frische Katalogprüfung vor Pending/POST und vor bestätigtem Readback. Keine
Änderung historischer Digests oder Claim atomarer Katalogbindung. Dokumentations-/Mock-
Nachweise sind kein Editions-/Installations-/Live-Nachweis. [Bedienung](asset-catalog-selections.md).

## E1 – Asset–Asset-Verknüpfungen lesen (Entwurf, 17.12.2026)

Offizieller Backend-Commit `b048c26e3e569bcbecd35b221663ff79c83506ef`, am 17.12.2026 über
`raw.githubusercontent.com` gelesen. Keine neue Route: weiterhin nur GET /links und
GET /cmdb/configitems/{configItemId} wie in 0.14. Kein Live-Test, keine Schreiboperation.

- [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
  GET /links (LinkSearch), GET /links/{LinkID}, GET /links/types (LinkTypeSearch); POST /links
  und DELETE /links/{LinkID} existieren, werden nicht verwendet.
- [LinkSearch-Operation](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/LinkSearch.pm):
  nur AND-Suchelemente Object/ObjectID/SourceObject/SourceKey/TargetObject/TargetKey/Type mit
  EQ gehen an den Core; mit Suchparameter keine DB-Limitierung. Ergebnis über LinkGet.
- [LinkObject::LinkSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/LinkObject.pm):
  Object+ObjectID erfasst Quelle ODER Ziel. Damit liefert dieselbe Suche wie in 0.14 auch
  ConfigItem–ConfigItem-Datensätze; die Objektpaarbegrenzung erfolgt per API-Filter
  SourceObject EQ ConfigItem **AND** TargetObject EQ ConfigItem.
- [Common::_ValidateFilter/_ApplyFilter](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Common.pm):
  Boolesche Filteroperatoren AND und OR sind zulässig; der Filter wirkt vor generischer
  Sortierung/Paging (wie 0.14 belegt). Die AND-Kombination ist **nicht live verifiziert**.
- **Bekannte mögliche GET-Nebenwirkung (neu dokumentiert, betrifft auch 0.14):**
  `ObjectLookup(Name => …)` führt `INSERT INTO link_object (name)` aus, wenn der
  Objektname noch nicht in `link_object` steht. LinkSearch ruft das für Object=ConfigItem
  bzw. Ticket auf. Ob diese Zeilen in jeder Installation schon vorhanden sind, ist **nicht
  verifiziert**. Daher ist E1 nur als ausdrücklich ausgewähltes Modul vorgesehen.
- **Bewusst nicht verwendet: Type als Suchparameter und GET /links/types.** Core-LinkSearch
  mit Type und [LinkTypeSearch](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Link/LinkTypeSearch.pm)
  rufen `TypeLookup(Name => …, UserID => …)` auf; das führt bei fehlendem Typ
  `INSERT INTO link_type` aus. LinkTypeSearch liest ausschließlich SysConfig
  `LinkObject::PossibleLink`/`LinkObject::Type` und kann dabei konfigurierte, aber noch
  nicht gespeicherte Typen anlegen. Fachliche Richtungsnamen bleiben deshalb einem
  gesonderten, standardmäßig deaktivierten Schritt (E2) mit Betreiberprüfung vorbehalten.
- [LinkType-Schema](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/LinkType.json)
  und `TypeGet`: Name, TypeID, SourceName, TargetName, Pointed (=1 nur bei verschiedenen
  Namen), dazu Source/Target als zulässiges Objektpaar. LinkTypeSearch spiegelt Paare
  verschiedener Objekttypen; Source/Target dort beschreiben erlaubte Paare, keine
  Richtung eines konkreten Links. Für E1 nicht abgerufen.
- [LinkObject::LinkAdd](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/LinkObject.pm):
  Links eines Objekts auf sich selbst werden abgelehnt. Ein Datensatz mit identischer
  Quelle und Ziel gilt im Client daher als ungültige Antwort.
- LinkGet löst Typ und Objektnamen nur per ID auf (`TypeLookup(TypeID)`,
  `ObjectLookup(ObjectID)`), ohne INSERT-Zweig.
- Asset-Referenzattribute in Klassendefinitionen sind ein anderer Mechanismus und gehören zu D.

Stand: Quellenanalyse und synthetische Tests, **nicht live verifiziert**. Keine Aussage zu
Start/Pro-Editionen, vollständiger Objekt- oder Berechtigungssicht.

## D2a – einzelne Kontaktreferenzen in Asset-Attributen lesen (Entwurf, 17.12.2026)

Offizieller Backend-Commit `b048c26e3e569bcbecd35b221663ff79c83506ef`, am 17.12.2026 über
`raw.githubusercontent.com` gelesen. **Keine neue Route und keine neue Feldauswahl:** weiterhin
nur GET /cmdb/configitems/{id} und GET /cmdb/configitems/{id}/versions/{versionId} mit
Data/Definition-Include wie seit 0.11. Kein Live-Test, keine Schreiboperation.

- [Contact-Attributtyp](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem/XML/Type/Contact.pm):
  `ValueLookup`/`ValidateValue` rufen `ContactGet(ID => Wert)` auf; gespeichert wird also die
  Kontakt-ID. Das Modul hat **keine** `InternalValuePrepare`/`ExternalValuePrepare`; der Wert
  wird deshalb unverändert als Content ausgegeben. `ValidateValue` verlangt beim Schreiben
  einen vorhandenen und – falls ValidID gesetzt – gültigen Kontakt (für D2b relevant).
  `ImportValuePrepare` löst E-Mail/Login/ID auf; das ist ein Import-, kein REST-Pfad und wird
  nicht nachgebildet. `ExportValuePrepare` liefert ggf. die E-Mail; nicht verwendet.
- [CMDB/Common::ConvertDataToExternal](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/Common.pm):
  Content ohne Typmodul-Aufbereitung unverändert, fehlender Content als leerer String;
  CountMax>1 als Liste. [ConfigItemVersionGet](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemVersionGet.pm)
  verwendet diese Umwandlung für `include=Data`. Ob die ID als JSON-String oder -Zahl
  serialisiert wird, ist aus dem Perl-Quelltext **nicht sicher ableitbar**; der Client
  akzeptiert deshalb positive Integer und kanonische positive Dezimalstrings.
- `CMDB/Common::_CheckValue` ruft `ValidateValue` nur beim Schreiben; Lesen prüft weder
  Existenz noch Gültigkeit des referenzierten Kontakts. Eine ausgegebene ID ist daher **kein
  Nachweis**, dass der Kontakt existiert, gültig oder für den Leser sichtbar ist.
- Kontaktnamen werden in D2a nicht aufgelöst. Die bestehende, gesondert gegatete
  0.12-Lesefunktion `kix_get_contact` (GET /contacts/{id}) bleibt dafür zuständig.
- [Organisation-Attributtyp](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem/XML/Type/Organisation.pm)
  besitzt **kein** `ValidateValue`; das Backend würde beliebige Werte speichern. Deshalb ist
  Contact der kleinere, besser abgesicherte erste Referenztyp. User-, TicketReference- und
  CIClassReference-Typen existieren am selben Commit, wurden für D2a nicht ausgewertet.

Stand: Quellenanalyse und synthetische Tests, **nicht live verifiziert**. Ob die Typen in
KIX 18 Start/Pro jeder Installation aktiviert bzw. in Klassen verwendet werden, ist offen.

## D2b – Kontaktreferenzen in Assets schreiben (Belege, Entwurf, 17.12.2026)

Offizieller Backend-Commit `b048c26e3e569bcbecd35b221663ff79c83506ef`, am 17.12.2026 über
`raw.githubusercontent.com` gelesen. **Keine neue Route:** Schreiben weiterhin ausschließlich
über das seit 0.11 belegte POST /cmdb/configitems bzw. POST /cmdb/configitems/{id}/versions;
Kontaktprüfung ausschließlich über das seit 0.12 belegte GET /contacts/{contactId}.
Nicht implementiert, kein Live-Test, keine Schreiboperation.

- [Contact-Attributtyp `ValidateValue`](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/System/ITSMConfigItem/XML/Type/Contact.pm):
  `return if !$Value;` – für falsche Werte (leer, `0`) gibt es **kein** `1`. Sonst
  `ContactGet(ID => Wert)`; ohne Daten Fehlertext `contact not found`; bei gesetzter ValidID
  `ValidLookup(ValidID) ne 'valid'` → `invalid contact`. Prüfung über das **System**-Objekt
  Contact, nicht über die API-Rechte des Writer-Kontos: Das Backend akzeptiert also auch
  Kontakte, die der Writer per GET /contacts/{id} nicht sehen dürfte (Quelltextlesart,
  nicht live geprüft). Kein `InternalValuePrepare` → Wert wird unverändert gespeichert.
- [CMDB/Common `_CheckData`/`_CheckValue`](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/Common.pm):
  `next if … !$Data->{$ItemKey}` – ein falscher Einzelwert (leer, `0`, fehlend) wird bei
  nicht verpflichtenden Feldern **gar nicht** validiert; bei Required/CountMin≥1 Fehler
  „missing“. `_CheckValue` verlangt `"$ValidateResult" eq "1"`, sonst HTTP-Fehler BadRequest
  „has an invalid value (<Text>)“. Listenelemente werden einzeln geprüft; ein leeres
  Listenelement würde dort durch `ValidateValue` als ungültig abgelehnt. Dummy-Gruppen:
  Hash-Wert, Unterfelder rekursiv mit dem Gruppenhash (bestehender 0.11-Payloadvertrag).
- `ConvertDataToInternal` (selbe Datei): skalarer Eintrag ohne `InternalValuePrepare` wird
  als `Content` übernommen. Daraus folgt die **Payloadform** für ein einzelnes Contact-Blatt
  unter einer einfachen Dummy-Gruppe: `Data: {"<Gruppe>": {"<Feld>": <Kontakt-ID>}}`, wie bei
  Text-/GeneralCatalog-Blättern. Ob das Backend nach dem Speichern eine JSON-Zahl oder einen
  String zurückliefert, bleibt **unverifiziert** (siehe D2a); Rückprüfung muss beide
  kanonischen Formen als dieselbe logische ID behandeln.
- `_RestorePreviousValue` (selbe Datei) übernimmt leere Inhalte aus der Vorversion nur, wenn
  ein `InternalValuePrepare` `RestorePreviousValue` setzt; Contact hat keines. Ein
  weggelassener/leerer Contact-Wert in einer neuen Version ist daher nach Quelltext ein
  **Leeren**, keine Erhaltung – deshalb müssen Updates beobachtete Werte vollständig erhalten.
- [ConfigItemVersionCreate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemVersionCreate.pm):
  ruft `_CheckConfigItemVersion(ConfigItem => …, Version => …)` **ohne** `Definition` auf.
  `_CheckData` iteriert dann über `@{undef}`; Perl autovivifiziert das in `foreach` zu einer
  leeren Liste (lokal mit Perl 5.38 und `strict` nachvollzogen). Nach Quelltextlesart wird
  beim **Versions-Update keine** Attributvalidierung ausgeführt – auch nicht
  `Contact::ValidateValue`; `Version.pm::VersionAdd` enthält ebenfalls keinen
  `ValidateValue`-Aufruf. Das Backend würde also auch nicht existierende oder ungültige
  Kontakt-IDs speichern. Bei der **Anlage** ([ConfigItemCreate](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/CMDB/ConfigItemCreate.pm)
  → `_CheckConfigItem`) wird die Definition übergeben und validiert. Folge für D2b: Die
  clientseitige Kontaktprüfung vor POST ist beim Update die **einzige** Existenz-/
  Gültigkeitsprüfung. **Nicht live verifiziert**; ein späterer Backend-Fix kann das ändern.
  Netzwerk-/Serverfehler nach Absenden bleiben unklar (Pending, kein Retry).
- [ContactGet-Operation](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Contact/ContactGet.pm):
  Customer-Sessions werden objektbezogen gefiltert (`Forbidden`), Agent-Sessions nur über
  die Ressourcenrechte; unbekannte ID `Object.NotFound`. Für die Vorabprüfung genügen
  `Contact.ID`/`Contact.ValidID`; keine Namen, E-Mail oder Includes nötig.
- **Gültigkeitsabbildung unverifiziert:** Das Backend vergleicht den *Namen* des Valid-Eintrags
  mit `valid`. Der Client sieht nur die ValidID; die Annahme „ValidID 1 = valid“ entspricht
  dem KIX-Standardbestand und D1 (GeneralCatalog ItemList valid_id=1), ist aber nicht für
  jede Installation belegt. Konservativ: nur ValidID 1 zulassen, sonst blockieren.
- **Kontaktrechte des Writers unverifiziert:** Ob ein minimal berechtigtes Writer-Konto
  GET /contacts/{id} lesen darf, hängt von der Rollenkonfiguration ab. D2b verlangt diese
  Leserechte für die Vorabprüfung; fehlende Rechte (403/404) blockieren vor dem POST.

Stand: Quellenanalyse, **nicht live verifiziert**, keine Implementierung. Start/Pro-Editionen,
Rollen- und Valid-Konfiguration realer Installationen offen.

## Ticket-Kataloge lesen (kix_list_ticket_catalogs)

Quellenbasis: `kix-service-software/kix-backend`, Commit
`b048c26e3e569bcbecd35b221663ff79c83506ef`, Routen in
[API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
`GET /system/ticket/queues`, `/states`, `/priorities`, `/types`. Antwortfelder laut Schemas
`Queue` (QueueID, Fullname, ValidID), `TicketState`, `Priority`, `TicketType` (ID, Name, ValidID).
`Queue.Name` ist nur das letzte Pfadsegment, deshalb wird Fullname verwendet.

403/404 erscheinen je Liste als `unavailable`; bei 403 nennt `missing_right` das Recht.

**Live geprüft am 21.12.2026** auf dem Testsystem (KIX 18.38.0, nur lesend):

- IDs (`QueueID` bzw. `ID`) und `ValidID` kommen als JSON-Zahlen, `Fullname`/`Name` als
  Zeichenketten. Ohne die oben genannten Rechte werden alle vier Listen abgelehnt.
- Alle vier Listen wurden mit der festen Projektion gelesen; `offset` verschiebt die Seite.
- Bei sechs Tickets passten Queue, Status und Priorität in ID und Name zu den Listen; der
  Typ wurde nicht gegengeprüft.
- Nicht belegt: mehr als eine volle Seite (höchstens sieben Einträge je Liste) und andere
  Versionen oder Editionen.

## Ticketfelder ändern (kix_prepare_ticket_fields / kix_set_ticket_fields)

Quellenbasis: `kix-service-software/kix-backend`, Commit
`b048c26e3e569bcbecd35b221663ff79c83506ef`, erneut gelesen am 24.12.2026.

- Routen laut [API.v1](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/API.v1):
  `GET /system/ticket/queues/:QueueID` (V1::Queue::QueueGet),
  `GET /system/ticket/priorities/:PriorityID` (PriorityGet),
  `GET /system/ticket/types/:TypeID` (TicketTypeGet), `GET /system/users/:UserID` (UserGet)
  und das seit 0.9 verwendete `PATCH /tickets/:TicketID` (TicketUpdate).
- Antwortfelder laut `doc/API/V1/schemas.src`: `Queue` (QueueID, Fullname, ValidID),
  `Priority` und `TicketType` (ID, Name, ValidID), `User` (UserID, UserLogin, ValidID,
  IsAgent; alle als Pflichtfelder, Ganzzahlen bzw. Zeichenkette). Feste Projektion je Abruf,
  keine Includes.
- [TicketPatchRequest](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/doc/API/V1/schemas.src/TicketPatchRequest.json):
  `Ticket.QueueID`, `TypeID`, `PriorityID`, `OwnerID`, `ResponsibleID` als Ganzzahlen.
- [TicketUpdate.pm](https://github.com/kix-service-software/kix-backend/blob/b048c26e3e569bcbecd35b221663ff79c83506ef/Kernel/API/Operation/V1/Ticket/TicketUpdate.pm):
  `Run` ergänzt ohne `State`/`StateID` die aktuelle `StateID`; `_TicketUpdate` entsperrt bei
  `close*`-Statustyp und verlangt bei `pending*` eine PendingTime. Reihenfolge der Setzer:
  Titel, Queue, Typ, Status, Kontakt/Organisation, Priorität, Besitzer, Verantwortlicher,
  Sperre, dynamische Felder; ein Fehler liefert sofort `Object.UnableToUpdate` und lässt
  frühere Setzer bestehen. Gleiche Werte werden übersprungen. Antwort: `TicketID` als
  Zeichenkette.
- Der Client prüft deshalb selbst: Ticket nur bei Statustyp `new`/`open`, jedes Ziel per
  Einzelabruf (ValidID 1, Benutzer zusätzlich IsAgent 1), Benutzer 1 ausgeschlossen.

**Live geprüft am 24.12.2026** auf dem Testsystem, nur der Prioritätswechsel: Einzelabruf
`/system/ticket/priorities/{id}`, Statusabruf, `PATCH /tickets/{id}` mit `PriorityID` und
Rückprüfung liefen im Schreibkonto ohne Fehler; die Sperre blieb unverändert.

**Nicht live verifiziert:** die Einzelabrufe für Queue, Typ und Benutzer (Rechte des
Schreibkontos, IDs/`ValidID`/`IsAgent` als Zahl oder Zeichenkette; der Client nimmt beides
an), ob ein Besitzerwechsel die Sperre unverändert lässt, welche Benachrichtigungen
tatsächlich versendet werden und mehrere Felder in einem PATCH. In welcher Form die
Priorität geliefert wurde, ist nicht protokolliert. Bedienung und Testablauf:
[Ticketfelder ändern](ticket-field-changes.md).

## Verweisfelder und Gruppen in Assets

Quellenbasis: `kix-service-software/kix-backend`, Commit
`b048c26e3e569bcbecd35b221663ff79c83506ef`, gelesen am 25.12.2026. Keine neuen Routen: gelesen
wird `GET /cmdb/configitems/{id}`, geschrieben über die bestehenden Asset-POSTs.

- `ITSMConfigItem/XML/Type/CIClassReference.pm`: Wert ist die numerische ConfigItemID. Das Modul
  hat kein `ValidateValue` und keine Wertaufbereitung; Existenz und Klasse prüft daher der Client.
- `Event/CIClassReference_RefreshLinks.pm`: Verweise erzeugen automatisch Verknüpfungen nach
  `ReferencedCIClassLinkType` und `ReferencedCIClassLinkDirection` (`Reverse`: Zielasset ist
  Quelle). Bei einer neuen Version werden Verknüpfungen dieses Typs zum alten Ziel gelöscht.
- CMDB-`Common.pm` (`ConvertDataToInternal`/`ConvertDataToExternal`): Ein Attribut mit `Sub` ist
  ein Hash, sein eigener Wert steht unter dem gleichen Schlüssel. CountMax 1 liefert einen Hash,
  CountMax größer 1 eine Liste.
- `MaxLength` kann in Definitionen als Zahl, Zeichenkette oder leer vorkommen.

**Live gelesen am 25.12.2026** (KIX 18): Standardklassen Computer, Hardware, Location, Building,
Room, Network, Software mit den genannten Feldarten. Die Klasse Service scheiterte bis dahin an der
Längenangabe; welche Form sie dort hat, ist nicht protokolliert.

**Live geschrieben am 30.12.2026** (KIX 18): einzelner Verweis (`Location`, `Reverse`) beim Anlegen
und Ändern, automatische Verknüpfung samt Austausch, Gruppenzeilen mit mehrwertigem Unterfeld,
Auswahl- und Verweisfeld (`ConnectedTo`, ohne `Reverse`).
Die Klasse Service ist mit der Korrektur lesbar.

`Base::Asset` wirkt je Klasse: `_CheckBasePermission` (`Operation/V1/Common.pm`, gleicher Commit)
prüft bei POST die `ClassID` der Anfrage vor der Ausführung und antwortet sonst mit 403.

**Nicht live verifiziert:** mehrwertige Verweise, mehrere Zeilen und das Löschen von Hand angelegter Verknüpfungen gleichen Typs.
