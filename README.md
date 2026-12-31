# kix-mcp-server

**Frag Claude nach deinen KIX-Tickets und Assets.** Dieses Programm verbindet KIX 18 mit Claude und
anderen KI-Programmen, die MCP unterstützen. Es läuft auf deinem eigenen Rechner.

> „Welche Tickets kamen diese Woche dazu, und welche Geräte betreffen sie?“

Ein unabhängiges Projekt, kein offizielles KIX-Produkt.

## Was es kann

| Bereich | Lesen | Schreiben, wenn du es einschaltest |
| --- | --- | --- |
| Tickets | suchen, Details, Artikel, Verlauf | anlegen, interne Notiz, Status, Priorität, Queue, Typ, Besitzer, Verantwortlicher |
| Assets | suchen, Felder, Auswahlwerte | anlegen, ändern |
| Verknüpfungen | Ticket–Asset, Asset–Asset | anlegen, entfernen |
| Kunden | Kontakte, Organisationen | – |
| FAQ | Kategorien; Artikel nur außerhalb des Desktop-Pakets | – |

**Schreiben ist ausgeschaltet, bis du es einrichtest.** Auch dann ändert Claude nichts allein: Es
bereitet einen Vorschlag vor, du prüfst ihn in einem eigenen Fenster und gibst ihn frei.

Tickets, Assets und Kontakte löschen kann der Server nicht.

## Loslegen

| | Schritt | Anleitung |
| --- | --- | --- |
| 1 | In KIX ein Lesekonto anlegen | [KIX vorbereiten](docs/kix-account-setup.md) |
| 2 | Programm installieren | [Claude Desktop auf dem Mac](docs/installation.md) · [Linux oder anderer Client](docs/native-installation.md) |
| 3 | Fragen stellen | [Erste Schritte](docs/getting-started.md) |
| 4 | Bei Bedarf: Schreiben | [Schreiben einrichten](docs/write-setup.md) |

[**Download**](https://github.com/mrtnzzzt3ch/kix-mcp-server/releases/latest) ·
[Alle Anleitungen](docs/index.md) · [Glossar](docs/glossary.md)

## Gut zu wissen

- Claude sieht nur, was das KIX-Lesekonto sehen darf. Inhalte, die Claude liest, werden Teil deines
  Chats und damit an den Anbieter des KI-Programms übertragen.
- Geprüft mit KIX 18.38. Ein getrennter Vergleich von KIX Start und Pro fehlt noch.
  [Was erprobt ist](docs/compatibility.md)
- Probiere das Schreiben zuerst in einem Testsystem aus. KIX kann bei Änderungen Benachrichtigungen
  verschicken.

## Mitmachen

[Änderungen je Version](CHANGELOG.md) · [Was als Nächstes kommt](ROADMAP.md) ·
[Für Entwickler](docs/development/index.md) · [Sicherheitslücke melden](SECURITY.md)

Lizenz: [Apache-2.0](LICENSE) für den eigenen Code. KIX und die verwendeten Bibliotheken behalten ihre
eigenen Lizenzen ([Herkunft](THIRD_PARTY.md)).
