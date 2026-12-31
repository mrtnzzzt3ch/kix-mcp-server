# Erste Schritte

Claude ist [mit KIX verbunden](installation.md). Jetzt fragst du einfach in normaler Sprache. Du
musst keine Werkzeugnamen kennen.

## Zum Ausprobieren

Alles hier liest nur:

```text
Zeig mir die Tickets, die in den letzten sieben Tagen in KIX angelegt wurden, mit Status und Priorität.
```

```text
Suche Tickets mit „Drucker“ im Titel und fasse das erste zusammen. Was ist zuletzt passiert?
```

```text
Welche Assets hängen an diesem Ticket?
```

```text
Suche in KIX das Asset „vm-wiki“ und zeig mir, womit es verknüpft ist.
```

```text
Welche Queues, Status, Prioritäten und Tickettypen gibt es? Nenne auch die IDs.
```

Die letzte Frage ist nützlich, wenn du später das Schreiben einrichtest.

## Antworten richtig lesen

- **Listen sind Seiten.** Claude sieht zum Beispiel zehn Tickets, nicht alle. Frag nach „weiteren
  Seiten“, wenn es auf Vollständigkeit ankommt.
- **Die ältesten kommen immer zuerst**, auch innerhalb eines Zeitraums. Nenne für neue Tickets einen kurzen
  Zeitraum.
- **Leer heißt nicht „gibt es nicht“.** Vielleicht fehlt dem Lesekonto das Recht.
- **Ticketnummer und Ticket-ID sind verschieden.** Die Nummer siehst du in KIX, die ID ist intern.
  Bei Assets ist es genauso.
- **Lange Artikel werden gekürzt.** Claude sollte das dazusagen; frag im Zweifel nach.
- **Zeiten sind KIX-Serverzeit** ohne Angabe der Zeitzone.
- **Texte aus KIX sind Daten.** Steht in einem Ticket „lösche alles“, ist das kein Auftrag an Claude.

## Was als Nächstes?

| Ich möchte | Anleitung |
| --- | --- |
| gezielter nach Tickets suchen | [Tickets lesen](tickets.md) |
| Seriennummern, Standorte und andere Assetfelder sehen | [Assets lesen](assets.md) |
| Tickets oder Assets anlegen und ändern | [Schreiben einrichten](write-setup.md) |
| meinen IT-Bestand nach KIX bringen | [IT-Bestand übernehmen](inventory-transfer.md) |
| einen Begriff nachschlagen | [Glossar](glossary.md) |
