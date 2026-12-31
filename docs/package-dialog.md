# Ein Paket, eine Einrichtung

Ab **0.30.0** heißt die normale Claude-Erweiterung schlicht **KIX**. Sie enthält Recherche
und optionale Schreibfunktionen. Kein zusätzlicher Dienst, kein Terminal für die Einrichtung.
Der Freigabehelfer bleibt für konkrete Vorschläge und offene Vorgänge zuständig.

**KIX-seitige Voraussetzung:** [Die beiden Konten und ihre Rollen vorbereiten](kix-account-setup.md).
Die Paketfelder vergeben keine KIX-Berechtigungen und legen keine Nutzer an.

## Neu installieren

1. Von der [Downloadseite](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/tag/v0.40.0)
   **kix-mcp-server-0.40.0.mcpb** herunterladen.
2. In Claude unter **Einstellungen → Desktop-App → Erweiterungen** hineinziehen oder über
   **Erweiterte Einstellungen → Erweiterung installieren** auswählen.
3. Verbindung und Lesekonto eintragen. Für reine Recherche alle Schreibschalter ausgeschaltet
   und die restlichen Schreibfelder leer lassen; die Schreibkontext-Vorgabe darf bleiben.
4. Speichern, Einrichtung abwarten und Claude vollständig neu starten. In einem neuen Chat
   `server_info` aufrufen: Version 0.40.0. Erst `kix_check_connection` prüft KIX mit dem Lesekonto.

Das Formular kann nur statische Felder anzeigen. Schreibfelder bleiben deshalb auch dann
sichtbar, wenn du nur recherchierst. Das ist kein Auftrag, sie alle auszufüllen.

## Was kommt in welches Feld?

| Feld | Bedeutung |
| --- | --- |
| Kennung dieser Verbindung | Technischer Kurzname für die Recherche, z. B. desktop |
| KIX API-Adresse | HTTPS-Adresse bis /api/v1; dieselbe Zielinstanz für Leser und Writer |
| KIX-Lesekonto / Passwort | Separater Agent mit Leserechten; Passwort nur im sensiblen Feld |
| Änderungen aktivieren | Standard aus; erst einschalten, wenn du Schreiben einrichten möchtest |
| Schreibkontext | Normalerweise writer; beim Umstieg unbedingt die bisherige Kennung behalten |
| Separates Schreibkonto / Passwort | Kein Fallback auf Leser-, Seed- oder andere Zugangsdaten |
| Fünf Funktionsschalter | Ticketanlage, interne Notiz, Statuswechsel, Assetanlage, Assetänderung einzeln erlauben |
| Zwei Verknüpfungsschalter / Erlaubte Verknüpfungstypen | Unveröffentlicht (nach 0.40.0), siehe [Verknüpfungen](link-writes.md#im-desktop-paket) |
| Ticketfelder ändern erlauben / fünf Ziel-Listen | Unveröffentlicht (nach 0.40.0), siehe [Ticketfelder ändern](ticket-field-changes.md#im-desktop-paket) |
| Vorhandenes Betreiberprofil | Optionaler Experten-/Umstiegsweg, siehe unten |
| Notizkanal-ID / Agent-Absendertyp-ID | Je genau eine an deiner Instanz geprüfte ID für interne Agentennotizen |
| Erlaubte Queue-/Ausgangsstatus-/Prioritäts-/Tickettyp-IDs | Vier begrenzte Listen für Ticketfunktionen, z. B. 1,2; positive eindeutige IDs, keine Wildcards |
| Erlaubte Zielstatus-IDs | Zusätzlich für Statuswechsel; nur nach bestehender Statusrichtlinie |
| Assetklassen und Feldpfade | z. B. 4:SectionGeneral.Model,SectionSoftware.OperatingSystem;5:General.Name |
| Erlaubte Asset-Einsatz-/Vorfallsstatus-IDs | Zwei geprüfte Listen für Assetfunktionen |
| Kontakte in Assets schreibend freigeben | Unveröffentlicht (nach 0.40.0), siehe [Kontaktreferenzen](asset-contact-references.md#im-desktop-paket-und-in-der-workbench) |
| Verweise auf andere Assets schreibend freigeben | Unveröffentlicht (nach 0.40.0), siehe [Verweise und Gruppen](asset-references-and-groups.md) |

IDs und Feldpfade sind installationsabhängig. Beispiele sind Syntaxbeispiele, keine
Empfehlung für Rechte oder konkrete Daten. Der Dialog kennt keine dynamischen KIX-Auswahllisten.

**Lesergrenzen bleiben getrennt:** Die Assetfeld-Eingabe konfiguriert ausschließlich den
Writer. Sie aktiviert weder zusätzliche Leser-Attribute noch Kontakt-E-Mail-Ausgabe. Diese
erweiterten Rechercheprofile bleiben dem [gezielten Dateikontext](customer-contexts.md) vorbehalten.

**Ticketfunktionen** brauchen beide Artikel-IDs und die vier Zuordnungslisten, auch wenn
zunächst nur Notizen gewünscht sind. **Assetfunktionen** brauchen Feldprofil und beide
Statuslisten. Statuswechsel benötigen zusätzlich Zielstatus. Mehrere Assetklassen werden
mit Semikolon getrennt; pro Klasse folgen nach dem Doppelpunkt die freigegebenen Pfade,
getrennt durch Komma. Kein JSON nötig – der Server übernimmt die Übersetzung.

## Schreibkonfiguration prüfen

`kix_writer_info` zeigt lokal:

- configuration_source: package_dialog;
- enabled_operations: tatsächlich gültig konfigurierte Operationen;
- configuration_errors: statische Hinweise für unvollständige/ungültige Operationen;
- helper_path: Pfad für die unabhängige Vorschlagsfreigabe, sobald ein Writer konfiguriert ist.

- policy_source: `dialog` oder `profile_file`. Mit Profildatei müssen die Richtlinienfelder des
  Dialogs leer bleiben; sonst sind alle Schreibfunktionen gesperrt und die Meldung nennt die
  betroffenen Felder (ohne Werte).

Eine Checkbox allein reicht nicht. Fehlende Zugangsdaten oder unvollständige Grenzen sperren
betroffene Operationen; Recherche bleibt nutzbar. Ungültige gemeinsame Ticketgrenzen sperren
alle betroffenen Ticketfunktionen. Ein Problem nur mit Assetfeldern sperrt keine gültigen Notizen.
Fehler an Workspace-/Profilablage sperren den gesamten Writer. Keine automatische Reparatur.

Die Diagnose ist kein KIX-Verbindungstest. Eine konkrete Vorbereitung prüft anschließend die
benötigten KIX-Ziele mit dem Schreibkonto, ohne die Geschäftsänderung auszuführen. Separate
Serverrechte sind weiterhin nötig; Profil und Checkboxen verleihen keine KIX-Berechtigungen.

## Vorhandenes Betreiberprofil weiterverwenden

Für den Umstieg kannst du dein bereits geprüftes privates JSON-Profil über das Dateifeld
wählen. **Die zehn nachfolgenden Policyfelder leer lassen.** API-Adresse, Schreibkonto und
Schreibkontext müssen zum Profil passen. Das Passwort kommt weiterhin separat in den Dialog.

Die Funktionscheckboxen bleiben maßgeblich: Nur Funktionen, die sowohl angehakt als auch im
Profil erlaubt sind, werden aktiv. Die Auswahl einer Datei schaltet selbst nichts frei. Der
Server verändert diese Quelldatei nicht. Bei Änderungen der Datei ist ein Neustart mit erneuter
Prüfung erforderlich; keine automatische Übernahme während eines laufenden Vorgangs.

## Von den zwei bisherigen Paketen umsteigen

1. Ausstehende/unklare Vorgänge zuerst prüfen. Keine Pending-Dateien löschen oder per neuem
   Kontext umgehen. Profile und Journale privat sichern; keine Dateien in den Chat kopieren.
2. **KIX Änderungen deaktivieren**, bevor der gemeinsame Writer genutzt wird. Auch einen alten
   manuellen MCP-Eintrag deaktivieren. Keine zwei aktiven Writer-Konfigurationen betreiben.
3. Das neue Paket über **KIX Recherche** installieren: gleicher interner Paketname
   kix-mcp-server, neuer Anzeigename KIX. Bestehende Leserfelder prüfen.
4. Für den Writer die bisherige Schreibkontextkennung, das Schreibkonto und Passwort eintragen.
   Zunächst am einfachsten das vorhandene Betreiberprofil auswählen und passende Funktionen
   anhaken. Nicht gleichzeitig manuelle Policyfelder ausfüllen.
5. Claude mit ⌘Q beenden, neu starten und mit server_info/kix_writer_info Version und
   Konfiguration prüfen. Den Helfer ausschließlich über den aktuell gemeldeten Pfad neu öffnen.

Die bisherige gemeinsame Workspaceidentität sowie Pläne/Journale/Freigaben bleiben erhalten.
Alte Profile liegen weiter unter workbench/profiles; der Dialog erzeugt passwortfreie
Momentaufnahmen unter workbench/dialog-profiles. Nichts wird automatisch aus anderen Ablagen
importiert. Identische vollständige Policies behalten ihren Hash; geänderte Funktionen oder
Grenzen machen alte Vorschläge wie bisher unbrauchbar. Ein neues Profil ist kein Retry-Knopf.

## Freigabe und Fehlerklärung

Der Helfer für Dialogprofile bietet nur **2 – Vorschlag prüfen/freigeben** (auch per
Enter) und **3 – Ungeklärten Vorgang abschließen**. Einrichtung erfolgt ausschließlich im
Paketdialog; eine versehentliche **1** erzeugt nur einen Hinweis und eine neue Abfrage.
Offene Vorschläge werden automatisch gefunden (siehe
[Writer-Paket, Abschnitt 6](writer-package.md#6-selbst-prüfen-und-freigeben)).
Er öffnet weiterhin ein Terminal; die Ablösung der konkreten Freigabeoberfläche ist ein
separates Thema. Kein Approval über MCP und keine automatische Geschäftsänderung.

Vollständigen Vorschlag unabhängig prüfen, genau diesen freigeben und erst dann ausführen.
Frist, Hash-/Zielbindung, Rückprüfung und Pending-Sperren bleiben unverändert. Details und
Grenzen des [lokalen Notizabschlusses](writer-package.md#wenn-die-notizanlage-fehlgeschlagen-ist)
und des [Abschlusses abgelehnter Asset-Anlagen](writer-package.md#wenn-eine-asset-anlage-abgelehnt-wurde)
gelten weiterhin. Das Aktualisieren oder Deaktivieren einer Erweiterung klärt keinen offenen Vorgang.

**Passwörter:** Claude übernimmt die sensiblen Felder und übergibt sie an den lokalen Prozess.
Der Server speichert sie nicht in Profilen oder Launchern. Wie beim bisherigen Paket können
sie in erweiterten Hostdetails sichtbar werden; diese Ansicht nicht als Screenshot teilen.

## Kompatibilität und Prüfgrenze

Kein zusätzlicher Port/Webdienst, kein Remote-Konnektor, weiterhin STDIO und macOS-MCPB.
Legacy-CLI und separater Writer-Einstieg bleiben im Code als Kompatibilitätswege erhalten;
der normale Build und Release liefern ein gemeinsames Paket. Windows ist nicht zugesichert.
Der tatsächliche Claude-Update-/Formularweg ist bis zur Notizvorbereitung über ein vorhandenes
Profil bestätigt: deaktivierter Standard und anschließende Aktivierung nur interner Notizen.
Die Ausführung unter 0.30 sowie der Live-Weg mit manuell eingegebenen Policyfeldern bleiben
offen. Paket-/Schema-/Prozesstests ersetzen diese Nachweise nicht.

## CMDB-Struktur ab0.31

Zusätzliche Leserfelder: **CMDB-Kataloge lesend erkunden** (Standard aus) und
**Klassenschemata lesend freigeben** (JSON-Liste, Standard `[]`). Beide sind unabhängig
von Writer-Schaltern und Asset-Wertprofilen. Details: [Discovery/Validierung](asset-discovery-and-validation.md).
Das gemeinsame Paket bietet nun41 Tools; die zwei Prüfwerkzeuge erzeugen keine Pläne oder Writes.


## Asset-Identifikation ab0.32

Das gemeinsame Paket bietet42 Tools. Neue JSON-Leserfelder (Standard jeweils `{}`):
**Asset-Identifikatoren freigeben** und **Asset-Attributwerte lesend freigeben**.
Sie sind getrennt von den vorhandenen Asset-Schreibfeldern. Die Ausführung interpretiert
Writer-Felder nicht als Reader-Freigabe. [Kriterien, Grenzen und Ergebnisse](asset-identification.md).

## Einzelne Auswahlwerte ab0.33

Das gemeinsame Paket bietet43 Tools. **Auswahlkataloge lesend freigeben** und
**Auswahlwerte schreibend freigeben** sind getrennte JSON-Profile. Readerstandard `{}`,
Writerstandard leer; ohne sie bleiben Katalogwerte gesperrt. [Schema und Beispiele](asset-catalog-selections.md).

## Optionale Leserfelder und Fehlerdiagnose ab0.33.1

Im gemeinsamen Paket entsprechen geleerte optionale JSON-Leserfelder ihren deaktivierten
Standardwerten: Schema-Klassen `[]`, Identifikatoren, Attributwerte und Auswahlkataloge `{}`.
Das gilt auch für ausschließliches Leerzeichen. Nicht leeres ungültiges JSON oder eine falsche
Struktur bleibt gesperrt. Zugangsdaten und Schreibprofile werden dadurch nicht ergänzt.

Die Eingabeformen unterscheiden sich:

| Formularfeld | Form und synthetisches Beispiel |
| --- | --- |
| Klassenschemata lesend freigeben | Liste: `[4]`, keine einzelne Zahl |
| Asset-Attributwerte lesend freigeben | Feldliste: `{"4":["SectionGeneral.Model"]}` |
| Auswahlkataloge lesend freigeben | Katalogbindung: `{"4":{"SectionGeneral.Type":"ITSM::ConfigItem::Computer::Type"}}` |
| Assetklassen und Feldpfade | Schreibprofil: `4:SectionGeneral.Model`; bei Betreiberprofildatei leer lassen |

Bei einer vorhandenen Betreiberprofildatei stammen die Schreibregeln ausschließlich daraus.
Zusätzliche Schreibregeln im Formular sind nicht kombinierbar. Leserfelder bleiben unabhängig.
Neue Einstellungen speichern und den Client vollständig neu starten; der Prozess lädt sie beim Start.

Fehler bei lokalen Leserregeln oder Antwortvalidierung der Asset-Lesewerkzeuge verlangen keine
Schreibfreigabe. Die Meldung bleibt redigiert; sie beweist keinen KIX-Rollenfehler.
Assetnummern bleiben JSON-Strings, auch wenn sie ausschließlich Ziffern enthalten. Eine
Umwandlung in Integer durch den Client wird abgewiesen; zusätzliche Anführungszeichen im
String oder erfundene Buchstaben sind keine Lösung. Tatsächlich gesendete Argumente prüfen.

## Gezielte Nummernsuche ab0.34

Das gemeinsame Paket bietet44 Werkzeuge. Für eine einzelne bekannte Assetnummer
`kix_identify_asset_by_number` mit verpflichtendem String verwenden. Bestehende
Identifikator-/Leserprofile bleiben erhalten; keine weiteren Einstellungen erforderlich.
Der kombinierte Aufruf bleibt kompatibel. [Vertrag und Grenzen](asset-identification.md).

## Gemeinsames CMDB-Profil ab 0.35

Optionales [CMDB-Profil](cmdb-profile.md) für Desktop und nativen STDIO-Betrieb.
Die separaten Leser-/Writer-Grenzen, Konten und Freigaben gelten weiter.
