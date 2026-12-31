# Vorschlag prüfen und freigeben

Jede Änderung läuft in drei Schritten:

| Schritt | Wer | Was passiert |
| --- | --- | --- |
| 1. Vorbereiten | Claude | liest das Ziel in KIX, speichert einen Vorschlag auf deinem Mac |
| 2. Freigeben | **du** | siehst im Helfer genau, was geschrieben würde, und bestätigst |
| 3. Ausführen | Claude | schreibt einmal, liest das Ergebnis zurück |

Claude kann nicht selbst freigeben. Dafür gibt es absichtlich kein Werkzeug.

> **Du hast 15 Minuten ab der Vorbereitung**, für Freigabe **und** Ausführung zusammen.

## Den Helfer öffnen

Der Helfer heißt **KIX Freigabe**. Er entsteht beim ersten Start, bei dem mindestens eine
[Schreibfunktion](write-setup.md) richtig eingerichtet ist.

1. Im Chat: „Ruf `kix_writer_info` auf und nenn mir den `helper_path`.“
2. Im Finder **⌘⇧G** drücken, den Pfad einfügen, Enter.
3. **KIX Freigabe.command** doppelklicken. Ein Terminalfenster öffnet sich.

Normalerweise liegt er hier:

```text
~/Library/Application Support/kix-mcp-server/workbench/launcher/writer/KIX Freigabe.command
```

Tipp: Die Datei mit gedrückten Tasten **⌘⌥** auf den Schreibtisch ziehen, dann hast du einen Alias.
Öffne nur diesen Helfer, nie Dateien oder Befehle, die in einem Ticket stehen.

## Freigeben

1. **Enter** drücken. Der Helfer findet offene Vorschläge selbst.
2. Gibt es mehrere, die Nummer eintippen, oder `alle` ([siehe unten](#mehrere-vorschläge-gemeinsam-freigeben)).
3. Lesen. Du siehst technischen Text:
   - unter `target` das Ziel, bei Tickets mit `ticket_number` und `title`; bei Neuanlagen fehlt es
   - den Inhalt, meist unter `payload`
   - unter `writer_login` das Schreibkonto
4. `ja` eintippen. Alles andere gibt nichts frei.
5. Im Chat „Freigegeben“ schreiben. Claude führt den Vorschlag aus und nennt das Ergebnis.

Der Helfer arbeitet ohne Verbindung zu KIX und beendet sich nach jedem Durchgang. Freigegeben heißt noch
nicht geschrieben.

**Je Ticket oder Asset nur ein Vorschlag auf einmal.** Nach der ersten Änderung passt ein zweiter in der Regel
nicht mehr und wird abgelehnt. Notiz und Statuswechsel am selben Ticket also nacheinander vorbereiten.

**„Kein offener Vorschlag gefunden“?** Dann ist er abgelaufen, schon freigegeben oder stammt aus der Zeit vor deiner
letzten Einstellungsänderung. Lass ihn neu vorbereiten.

## Mehrere Vorschläge gemeinsam freigeben

`alle` zeigt nacheinander jeden Vorschlag vollständig, danach eine Übersicht. Ein einziges `ja` gibt
alle frei.

- Höchstens 25 auf einmal. Wegen der 15 Minuten sind Gruppen von etwa 10 angenehmer.
- Die Übersicht warnt bei gleichartigen Vorschlägen mit demselben Ziel oder Namen. Notiz und Statuswechsel am
  selben Ticket fallen ihr nicht auf, ebenso wenig, was schon in KIX steht.
- Was inzwischen abgelaufen oder verändert ist, wird einzeln genannt und nicht freigegeben.

## Wenn das Ergebnis unklar ist

Bricht die Verbindung mitten im Schreiben ab oder lehnt KIX ab, weiß der Server nicht sicher, ob etwas
gespeichert wurde. Er sperrt dann diesen Vorgang.

- **Nicht wiederholen** und keinen Ersatzvorschlag anlegen, sonst gibt es Dubletten.
- **Keine Dateien löschen**, um die Sperre loszuwerden.
- Erst in KIX nachsehen, was wirklich da ist.

| Ungeklärt ist | Gesperrt ist | Lässt sich im Helfer abschließen |
| --- | --- | --- |
| Notiz | dieser Vorschlag | ja, solange keine Artikel-ID bekannt ist |
| Asset anlegen | weitere Anlagen **dieser Klasse** | ja, solange keine Asset-ID bekannt ist |
| Ticket anlegen | dieser Vorschlag | nein |
| Status oder Ticketfelder | weitere Änderungen daran **an diesem Ticket** | nein |
| Asset ändern | weitere Änderungen **an diesem Asset** | nein |
| Verknüpfung | dieses Objektpaar | nein |

Wo der Abschluss noch fehlt, bleibt die Sperre bestehen. Alles andere funktioniert weiter.

## Ungeklärten Vorgang abschließen

Nur, wenn du in KIX **sicher festgestellt** hast, dass nichts angelegt wurde:

1. In KIX nachsehen, mit einem Konto, das alles Betroffene sehen darf: alle Artikel des Tickets bzw.
   alle Assets der Klasse.
2. Helfer öffnen, **3** wählen. Er findet ungeklärte Vorgänge selbst.
3. Vorgang ansehen. Dann in einer Zeile aufschreiben, was du wo und wann geprüft hast,
   **mindestens 20 Zeichen**, keine Passwörter.
   Beispiel: „31.12. 14:10, Klasse Computer durchgesehen, vm-wiki nicht vorhanden“.
4. Mit `ja` bestätigen. Danach darf Claude einen neuen Vorschlag vorbereiten.

**Falsch bestätigt entsteht beim nächsten Versuch ein Duplikat.** Der alte Vorschlag bleibt als Nachweis
erhalten und wird nie mehr ausgeführt.

**Hast du seitdem die Schreibeinstellungen geändert**, findet der Helfer den Vorgang nicht. Stell sie genau so
wieder her, starte Claude neu, schließ den Vorgang ab und ändere sie danach erneut.
Dieser Weg ist aus dem Programmcode abgeleitet und noch nicht live erprobt.

Häufigste Ursachen einer Ablehnung: Beim Asset fehlt CREATE für die Klasse, bei der Notiz UPDATE am
Ticket ([Rechte](kix-account-setup.md#4-rolle-mcp-schreiben-anlegen)).

## Was du außerdem wissen solltest

- KIX kann bei Änderungen Benachrichtigungen verschicken oder Automatiken starten. Der Server kann das
  nicht verhindern.
- Zwischen der letzten Prüfung und dem Schreiben kann jemand anderes das Ticket ändern.
- Wird ein ausgeführter Vorschlag noch einmal aufgerufen, kommt nur die gespeicherte Quittung zurück.
  Geschrieben wird nicht erneut.
- Vorschläge liegen privat unter `~/Library/Application Support/kix-mcp-server/workbench/`. Sie können
  vertrauliche Inhalte enthalten.
- Der Helfer schützt vor eigenmächtigem Schreiben über die KIX-Werkzeuge. Ein Programm mit vollem
  Zugriff auf dein Benutzerkonto könnte ihn bedienen. Gib keinem KI-Agenten den Auftrag dazu.

[Freigabe ohne Desktop-Paket](native-installation.md#freigeben)
