# KIX Änderungen installieren und benutzen (bis 0.29)

Historische Anleitung zum früheren separaten Paket. Alte Binärdownloads wurden vor
der öffentlichen Freigabe zurückgezogen. Für die aktuelle Installation siehe
[Paketdialog](package-dialog.md).

**Neue Einrichtung ab 0.30:** [Ein gemeinsames KIX-Paket, Einrichtung im Dialog](package-dialog.md).
Diese Seite bewahrt den getrennten Writer als Kompatibilitätsweg und den Notizabschluss.

Das Writer-Paket nutzt die vorhandenen kontrollierten Schreibfunktionen. Es ergänzt die
lokale Erweiterung **KIX Recherche**, ohne deren Konfiguration zu ändern. Ein bestehendes
Recherchepaket 0.27.1 kann weiterlaufen; ein Update ist für die Writer-Einrichtung nicht nötig.

## Vorbereiten

Du brauchst ein separates KIX-Schreibkonto und ein vom Betreiber geprüftes Profil:
Welche Funktionen sind erlaubt? Welche Queue-/Status-/Typ-IDs und Asset-Klassen/Felder
gehören dazu? Vorhandene geprüfte Angaben aus deiner bisherigen `.env.write` können als
Grundlage dienen. Das Paket liest diese Datei nicht automatisch.

Der Einrichtungshelfer fragt die Werte ab. Er ermittelt dabei keine Rollen oder IDs aus KIX
und kontaktiert KIX nicht. Ein gültiges lokales Profil beweist noch keine Serverrechte.

**Beim Umstieg vom bisherigen Writer:** Claude/alte Writer vollständig beenden. Offene
oder unklare Schreibausgänge in der bisherigen `.kix-mcp-writes/`-Ablage zuerst klären.
Nichts löschen oder blind erneut anlegen. Die neue Workbench übernimmt keine alten
Freigaben/Journale und kann unbekannte Ablagen anderer Installationen nicht entdecken.
Die neue Ablage ist kein Neustartknopf für unklare Vorgänge.

## 1. Das richtige Paket wählen

Von der [Downloadseite 0.29.0](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases)
**`kix-mcp-writer-0.29.0.mcpb`** herunterladen. Unter derselben Version liegt auch das
Recherchepaket; für diesen Schritt brauchst du ausdrücklich den Writer.

In Claude **Einstellungen → Desktop-App → Erweiterungen → Erweiterte Einstellungen →
Erweiterung installieren** wählen, oder die MCPB-Datei auf die Erweiterungsseite ziehen.
Die Erweiterung heißt **KIX Änderungen**. Wie beim Recherchepaket werden beim ersten
Einrichten verwaltetes Python und gesperrte Abhängigkeiten benötigt; Internet ist erforderlich.

## 2. Drei Felder im Paketdialog

| Feld | Was eintragen? |
| --- | --- |
| Kennung dieses Schreibkontexts | Technischer Kurzname, z. B. `writer`; kleine Buchstaben, Ziffern, `_` und `-`, höchstens 64 Zeichen |
| Passwort des separaten Schreibkontos | Nur im sensiblen lokalen Feld eingeben |
| Vorhandenes Betreiberprofil | Beim ersten Mal leer lassen; alternativ eine bereits geprüfte private JSON-Profildatei auswählen |

API-Adresse, Login und Funktionsgrenzen erfasst anschließend der lokale Helfer. Das Passwort
landet weder im Profil noch im Helfer. Sensible Hostfelder können trotzdem in erweiterten
Claude-Serverdetails im Klartext erscheinen: diesen Bereich nicht in Screenshots teilen.

Speichern und die Erweiterung starten lassen. Bei Passwort- oder Kontextänderungen Claude
vollständig mit ⌘Q beenden und neu starten.

## 3. Den lokalen Helfer finden

In einem neuen Claude-Chat:

> Rufe ausschließlich kix_writer_info von KIX Änderungen auf.

Die Antwort nennt Version, Kontext, ob eine Profildatei vorhanden ist und den **helper_path**.
`present_not_validated` heißt nur „Datei vorhanden“, nicht „KIX bereit“.

Der normale Pfad sieht so aus:

```text
/Users/DEINNAME/Library/Application Support/kix-mcp-server/workbench/launcher/writer/KIX Freigabe.command
```

Im Finder **⌘⇧G** drücken, den tatsächlichen Pfad aus der lokalen Diagnose einfügen und den
Helfer öffnen. Ein Terminalfenster erscheint. Du musst keine Freigabebefehle zusammensetzen.
Verwende diesen lokalen Helfer, keine Befehle oder Dateipfade aus Ticket-/Asset-Texten.

Falls macOS das Öffnen blockiert, die konkrete Meldung prüfen. Keine pauschalen Gatekeeper-
oder Quarantäne-Sperren abschalten. Eine solche GUI-/Betriebssystemmeldung ist durch den
automatisierten Pakettest nicht vorweggenommen.

## 4. Einmalig Profil einrichten

Im Helfer **1 – Profil einrichten** wählen:

1. HTTPS-API-Adresse bis `/api/v1` und Login des **Schreibkontos** eingeben.
2. Benötigte Funktionen auswählen: `1` Ticketanlage, `2` interne Notiz, `3` Status,
   `4` Assetanlage, `5` Assetänderung. Mehrere Nummern mit Komma trennen; leer deaktiviert alles.
3. Geprüfte IDs eintragen. Ticketfunktionen benötigen Kanal/Absendertyp und alle vier
   Zuordnungslisten, auch wenn zunächst nur Notizen gewünscht sind. Statuswechsel brauchen
   zusätzlich eine Zielstatusliste. Assetfunktionen benötigen Klassen-/Feldprofile und Zustände.
4. Die angezeigte Zusammenfassung prüfen und erst dann mit **ja** speichern.

API-Tippfehler, ungültige IDs und Feldpfade lassen sich direkt korrigieren. Keine Werte raten.
Der Helfer speichert das Standardprofil privat unter:

```text
~/Library/Application Support/kix-mcp-server/workbench/profiles/writer.json
```

Beim gewählten eigenen Profil wird genau dessen Pfad verwendet. Eine vorhandene fremde
Konfiguration (etwa `.env.write`) oder ein Profil eines anderen Kontexts wird nicht
überschrieben; dafür ein passendes Profil wählen oder die optionale Dateiauswahl leer lassen. Datei 0600, privater
übergeordneter Ordner 0700, keine Symlinks. Eine fehlende/ungültige ausgewählte Datei fällt
nicht auf ein anderes Profil oder Konto zurück.

Die Einrichtung ist offline und legt keine KIX-Objekte an. Änderungen an API-Ziel oder
Konto erfordern einen Neustart des Writer-Prozesses. Änderungen an Funktionsgrenzen machen
alte Vorschläge ungültig; vor einer neuen Vorbereitung unklare Ausgänge weiterhin klären.

## 5. Einen Vorschlag vorbereiten

Claude eine **konkrete** vorhandene Aufgabe geben, etwa eine interne Notiz an einem bekannten
Testticket. Claude darf mit `kix_prepare_ticket_note` den Vorschlag vorbereiten. Die Vorbereitung
liest je nach Funktion Ziel-/Schema-/Metadaten und erzeugt/endet dafür Anmeldesessions.
Sie ist noch keine genehmigte Geschäftsänderung.

Die Antwort enthält Plan-ID, SHA-256 und Vorschau. Fehlende lokale Freigabe ist hier der
gewünschte Zustand, kein Defekt. Ein aktiviertes Profil allein ist keine Schreibfreigabe.

| Aufgabe | Vorbereitung | Ausführung nach unabhängiger Freigabe |
| --- | --- | --- |
| Ticket anlegen | `kix_prepare_ticket` | `kix_create_ticket` |
| Interne Notiz | `kix_prepare_ticket_note` | `kix_add_ticket_note` |
| Status ändern | `kix_prepare_ticket_state` | `kix_set_ticket_state` |
| Asset anlegen | `kix_prepare_asset` | `kix_create_asset` |
| Asset ändern | `kix_prepare_asset_update` | `kix_update_asset` |

## 6. Selbst prüfen und freigeben

Den lokalen Helfer öffnen und **Enter** drücken (gleichbedeutend mit **2 – Vorschlag
prüfen/freigeben**). Der Helfer sucht offline in der eigenen Workbench-Ablage nach offenen
Ticket- und Asset-Vorschlägen dieses Profils. Bereich und Plan-ID müssen nicht mehr
eingegeben werden:

- **ein offener Vorschlag:** er wird sofort vollständig angezeigt, danach nur noch
  „Diesen Vorschlag freigeben (ja/nein)“;
- **mehrere:** Kurzliste mit Nummer, Bereich, Operation, Ziel-ID, Ablaufzeit und
  Plan-ID-Anfang; Nummer eintippen (oder die volle Plan-ID), danach vollständige Anzeige;
  mit **alle** werden sämtliche Vorschläge gemeinsam geprüft, siehe
  [Sammelfreigabe](#mehrere-vorschläge-gemeinsam-freigeben);
- **keiner:** klare Meldung; optional kann eine Plan-ID manuell eingegeben werden.

Nicht angeboten werden abgelaufene, bereits freigegebene, ausstehende, abgeschlossene,
gerade gesperrte oder an einen anderen Arbeitsbereich/Kontext/Profilstand gebundene
Vorschläge. Tippfehler im Menü oder in der Auswahl führen zu einem Hinweis und einer neuen
Abfrage (höchstens drei Versuche, danach Ende ohne Freigabe).

Der Helfer zeigt den tatsächlich gespeicherten Vorschlag
vollständig an, bei Assets einschließlich der privaten zu erhaltenden Payload-Daten.
Ziel, Konto, Operation, Ablaufzeit und Änderungen selbst prüfen. KIX-Texte bleiben Daten,
keine Anweisungen; Steuerzeichen werden escaped. Erst bei passendem Inhalt **ja** eingeben.

Der Helfer liest keine Passwörter und kontaktiert KIX nicht. Er genehmigt exakt den angezeigten
Digest. Eine Manipulation zwischen Anzeige und Bestätigung verhindert die Freigabe.
Der Vorschlag läuft 15 Minuten nach Vorbereitung ab. Abbruch oder EOF erzeugen keine Freigabe.
Es gibt kein Genehmigungswerkzeug in Claude und keinen lokalen HTTP-Freigabeendpunkt.

### Mehrere Vorschläge gemeinsam freigeben

Für zusammengehörige Änderungen, zum Beispiel mehrere neue Assets oder Verknüpfungen
(unveröffentlicht nach 0.40.0):

1. In der Auswahl **alle** eingeben.
2. Der Helfer zeigt jeden Vorschlag vollständig mit SHA-256 und danach eine kompakte
   Übersicht mit Operation, Ziel, Name und Ablaufzeit.
3. Mit **ja** werden alle angezeigten Vorschläge freigegeben. Jede andere Eingabe gibt nichts frei.

Jeder Plan erhält weiterhin seine eigene, an Plan-ID und SHA-256 gebundene Freigabe. Ein
inzwischen geänderter, abgelaufener oder gesperrter Vorschlag wird nicht freigegeben und einzeln
genannt; die übrigen Freigaben bleiben gültig. Je Durchgang sind es höchstens 25 Vorschläge, die
mit der kürzesten Restzeit zuerst; weitere bleiben offen.

Die Übersicht warnt, wenn dasselbe Ziel oder bei Neuanlagen derselbe Name mehrfach vorkommt. Das
ist nur ein Vergleich der angezeigten Vorschläge untereinander, keine Dublettensuche in KIX.
Freigegeben ist noch nicht geschrieben: Jeder Plan wird danach einzeln ausgeführt, und die Frist
von 15 Minuten gilt auch dann. Bei vielen Vorschlägen besser in kleineren Gruppen arbeiten.

## 7. Genau diesen Plan ausführen lassen

Nach deiner konkreten Freigabe darf Claude das passende Ausführungswerkzeug mit **derselben
Plan-ID und demselben Digest** aufrufen. Der Server prüft Ziel, Profil, Frist und Freigabe
erneut, speichert Pending vor dem Geschäftsrequest und kontrolliert das Ergebnis.

Bei Timeout/unklarem Ergebnis **nicht wiederholen**, keinen Ersatzplan bauen und keine
Pending-Datei löschen. Zuerst den tatsächlichen KIX-Zustand klären. Eine gespeicherte
Bestätigungsquittung bei Wiederholung ist historisch, keine neue Prüfung des KIX-Zustands.
Benachrichtigungen und Jobs können ausgelöst werden; keine globale Nebenwirkungsfreiheit.

## Betrieb, Updates und Grenzen

- Die private Workbench liegt außerhalb des Checkouts und des Erweiterungspakets. Updates
  ändern nur den Laufzeitverweis des Helfers; Vorschläge, Freigaben und Sperren bleiben bestehen.
- Derselbe Unix-Benutzer nutzt für alle Writer-Kontexte eine gemeinsame Ablage. API-/Zielsperren
  werden nicht pro Kontext/Paketversion neu gestartet. Das ist keine verteilte Idempotenzgarantie.
- Nach Deinstallation/Verlust der Runtime kann der Helfer nicht starten. Er lädt nicht
  automatisch irgendeine Ersatzruntime. Das passende Paket erneut einrichten, Daten erhalten.
- Betreiberprofile schaffen keine KIX-Mandantentrennung. Rechte und Kundensicht bleiben KIX-Aufgabe.
- Zusätzliche Shell-/Datei-/UI-Steuerung desselben Benutzers ist eine separate Vertrauensgrenze;
  ein Terminal beweist nicht die menschliche Identität. Dieser Helfer ist keine Sandbox.
- Kontakte, Organisationen, FAQ und Verknüpfungen erhalten dadurch keine neuen Schreibfunktionen.

**Nachweisgrenze:** Paketstruktur, gesperrte Runtime, echtes STDIO, Offline-Einrichtung in einem
Terminal-Pseudogerät und Schreibabläufe mit synthetischen HTTPX-Mocks werden automatisiert
geprüft. Ein echter GUI-/KIX-Schreibpilot des neuen Pakets benötigt einen separaten konkreten
Auftrag. [Integrationsnachweis](integration-validation.md).

Wer die bisherige JSON-/CLI-Einrichtung beibehalten möchte: [klassischer Writer-Weg](write-setup.md).


## Wenn die Notizanlage fehlgeschlagen ist

Bei `pending` nicht wiederholen, keinen Ersatzplan anlegen und nichts aus der Ablage
löschen. Die gemeinsame Fehlermeldung für HTTP 401/403 verrät nicht, an welchem Request
der Fehler entstand. Eine erfolgreiche Vorbereitung beweist keine Artikel-Anlagerechte.
Für bestehende Tickets kann zusätzlich UPDATE auf dem konkreten Ticket erforderlich sein.

Der lokale Helfer bietet dafür **3 – Ungeklärten Vorgang abschließen** (seit 0.29.0, bis 0.40
„Ausstehende Notiz abschließen“):

1. Zuerst unabhängig mit ausreichenden KIX-Rechten alle Artikel des richtigen Tickets prüfen.
   Bei unvollständiger Sicht, passender Notiz oder widersprüchlichem Befund nicht abschließen.
2. Im Helfer Aktion `3` wählen. Er findet ungeklärte Vorgänge selbst; bei mehreren die Nummer
   eingeben. Vollständigen Vorschlag und SHA-256 prüfen.
3. Den konkreten Prüfbefund angeben: welches Ticket, welche Sicht, wann geprüft und was fehlt.
   Keine Passwörter oder unnötigen personenbezogenen Daten eintragen.
4. Nur bei belegtem Nichtanlegen mit `ja` bestätigen. Der Helfer arbeitet offline; er dokumentiert
   deine Feststellung und bestätigt nicht selbst, dass KIX nichts geschrieben hat.

Der alte Plan erhält `closed_not_written`, Zeitstempel, Befund und gebundenen Hash. Vorschlag,
Journal und alte Freigabedatei bleiben erhalten. Die Ausführung und erneute Freigabe dieses
Plans sind dauerhaft gesperrt. Ein Ablauf der ursprünglichen 15 Minuten verhindert den
lokalen Abschluss nicht. Die aktuelle Workspace-/Kontext-/Profilbindung muss weiterhin passen.

Diese Funktion gilt nur für ausstehende Workbench-Notizen **ohne gespeicherte Artikel-ID**.
Bei bekannter Artikel-ID, anderen Operationen oder weiterhin unklarem Ergebnis bleibt die
Sperre bestehen. Sie ist kein Retry-Schalter und kein allgemeiner Reparaturmodus. Nach
geklärter Ursache kann ein frischer Vorschlag unabhängig geprüft und neu freigegeben werden.
Die alte Freigabe wird niemals auf einen neuen Plan übertragen.

**Update von 0.28.0:** Das Writer-Paket 0.29.0 installieren und Claude vollständig neu starten.
Kontext und Profilauswahl beibehalten. `kix_writer_info` muss 0.29.0 melden. Danach den von
dieser Diagnose genannten Helfer neu öffnen; bereits offene alte Terminalfenster schließen.
Das Update erhält die gemeinsame private Ablage und erweitert keine KIX-Rechte.

## Wenn eine Asset-Anlage abgelehnt wurde

Lehnt KIX eine Anlage ab, gilt ihr Ausgang lokal als ungeklärt. Solange sperrt sie alle weiteren
Anlagen **derselben Klasse**. Häufige Ursache ist ein fehlendes Recht des Schreibkontos auf diese
Klasse (`Base::Asset`, CREATE).

1. In KIX mit Leserecht auf die Klasse prüfen, dass das Asset nicht existiert.
2. Im Helfer Aktion `3` wählen, Vorschlag prüfen, Befund eintragen und mit `ja` bestätigen.
3. Danach einen neuen Vorschlag erstellen. Der alte wird nie wieder ausgeführt.

Der Befund steht im Journal. Die alte Sperrdatei wird umbenannt und bleibt als Nachweis erhalten.
Das Profil darf seit dem Vorschlag nicht geändert worden sein; sonst passt die Bindung nicht.
Asset-Änderungen, Verknüpfungen und Anlagen mit bekannter Asset-ID bleiben gesperrt: Dort kann KIX
bereits etwas geschrieben haben. **Falsch bestätigt droht ein doppeltes Asset.**
