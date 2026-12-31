# KIX vorbereiten: Konten und Rollen

Der Server meldet sich mit eigenen technischen Konten an KIX an. Diese Seite zeigt, wie ein
KIX-Administrator sie anlegt. Der Server selbst legt keine Nutzer oder Rollen an.

| Du möchtest | Konten | Rollen |
| --- | --- | --- |
| nur lesen | ein Lesekonto | MCP Lesen |
| auch schreiben | zusätzlich ein Schreibkonto mit eigenem Passwort | MCP Lesen **und** MCP Schreiben |

Es bleibt bei **zwei Rollen**. Lege nicht je Funktion eine neue an: Das wird schnell
unübersichtlich, und am Ende weiß niemand mehr, welches Recht woher kommt. Welche
Schreibfunktionen benutzt werden dürfen, regelst du zusätzlich im [Paketdialog](write-setup.md).

Die Namen der Konten und Rollen sind frei wählbar. Hier heißen sie `example-reader`,
`example-writer`, **MCP Lesen** und **MCP Schreiben**.

## 1. Umfang festlegen

Einige Rechte gelten je Team (Queue) oder je Assetklasse. Entscheide vorher:

| Umfang | Ziel bei `Base::Ticket` und `Base::Asset` | Geeignet für |
| --- | --- | --- |
| alles | `*` | Testsystem |
| ausgewählte Teams und Klassen | je Team-ID bzw. Klassen-ID ein eigener Eintrag | produktives KIX, empfohlen |

**So findest du die IDs:** Team unter **Admin → Ticket → Teams**, Klasse unter **Admin → Assets →
Asset-Klassen** öffnen. Die ID steht in der Adresse der Seite oder im Linkziel, wenn du mit der
Maus darüberfährst ([KIX-Anleitung](https://docs.kixdesk.com/start/de/administration/grundlagen/ids-von-objekten-ermitteln.html)).

## 2. Rolle „MCP Lesen“ anlegen

**Admin → Nutzerverwaltung → Rollen/Berechtigungen → Neue Rolle** (englische Oberfläche: User
Management → Roles/Permissions → New Role).

| Feld | Eintragen |
| --- | --- |
| Name | `MCP Lesen` |
| Nutzungskontext | Agentenportal |
| Zugang zum Admin-Modul erlauben | aus |
| Gültigkeit | gültig |

Diese 20 Berechtigungen eintragen:

| Typ | Ziel | Recht | Wofür |
| --- | --- | --- | --- |
| Base::Ticket | `*` oder Team-ID | READ | Tickets der Teams |
| Base::Asset | `*` oder Klassen-ID | READ | Assets der Klassen |
| Ressource | `/tickets` | READ | Tickets, Artikel, Historie |
| Ressource | `/cmdb` | READ | Assets |
| Ressource | `/cmdb/configitems` | READ | Assets |
| Ressource | `/contacts` | READ | Kontakte |
| Ressource | `/organisations` | READ | Organisationen |
| Ressource | `/links` | READ | Verknüpfungen |
| Ressource | `/system/ticket` | READ | Zwischenebene |
| Ressource | `/system/ticket/queues` | READ | Namen der Queues |
| Ressource | `/system/ticket/states` | READ | Namen der Status |
| Ressource | `/system/ticket/priorities` | READ | Namen der Prioritäten |
| Ressource | `/system/ticket/types` | READ | Namen der Tickettypen |
| Ressource | `/system/ticket/*` | **kein Häkchen** | begrenzt die Vererbung |
| Ressource | `/system/cmdb` | READ | Zwischenebene |
| Ressource | `/system/cmdb/classes` | READ | Klassen und ihre Felder |
| Ressource | `/system/faq` | READ | Zwischenebene |
| Ressource | `/system/faq/categories` | READ | FAQ-Kategorien |
| Ressource | `/watchers` | DENY | sperrt Beobachter |
| Ressource | `/tickets/*/articles/*/flags` | DENY | sperrt Gelesen-Markierungen |

**Nur ausgewählte Teams oder Klassen?** Dann **ersetzt** je ID eine eigene Zeile die Zeile mit `*`. Steht `*`
noch daneben, ist nichts eingeschränkt.

**Warum die drei besonderen Zeilen?** KIX vererbt Rechte an Unterpfade. Ohne den leeren Eintrag
`/system/ticket/*` gälte das Leserecht auch für alles andere unter `/system/ticket`. Die beiden
DENY-Zeilen nehmen Schreibrechte weg, die über die Basisrolle oder andere Rollen hereinkommen
können. Der Server braucht beides nicht. Die Sternchen im letzten Ziel gehören zum Muster und
werden so eingetragen.

**Was fehlt hier?** `/system/generalcatalog` (Auswahlwerte und Assetstatus) und `/system/users`
(Bearbeiternamen) liefert im Auslieferungsstand von KIX bereits die Basisrolle `Agent User`. Hast
du sie verändert und bleiben Auswahlwerte gesperrt, ergänze `/system/generalcatalog` mit READ.

## 3. Lesekonto anlegen

**Admin → Nutzerverwaltung → Nutzer → Neuer Nutzer.**

| Feld | Eintragen |
| --- | --- |
| Zugang | Agentenportal |
| Login | `example-reader` |
| Passwort | eigenes, starkes Passwort |
| Rollen | `MCP Lesen` |
| Gültigkeit | gültig |

`Agent User` setzt KIX beim Agentenportal selbst. Weitere Rollen bekommt das Konto **nicht**: kein
`Superuser`, kein `Ticket Agent`, kein `Asset Maintainer`. Auch `Ticket Reader` und `FAQ Reader`
bringen Schreibrechte mit. Ein persönliches Administratorkonto ist kein Ersatz.

Nur lesen? Dann weiter mit der [Installation](installation.md).

## 4. Rolle „MCP Schreiben“ anlegen

Gleicher Weg wie in Schritt 2, Name `MCP Schreiben`. Fünf Berechtigungen:

| Typ | Ziel | Rechte | Wofür |
| --- | --- | --- | --- |
| Base::Ticket | `*` oder Team-ID | CREATE, READ, UPDATE | Tickets der Teams |
| Base::Asset | `*` oder Klassen-ID | CREATE, READ, UPDATE | Assets der Klassen |
| Ressource | `/tickets` | CREATE, READ, UPDATE | Tickets, Notizen, Status, Felder |
| Ressource | `/cmdb/configitems` | CREATE, READ, UPDATE | Assets anlegen und ändern |
| Ressource | `/links` | CREATE, READ, DELETE | Verknüpfungen anlegen und entfernen |

Auch hier gilt: entweder `*` oder einzelne IDs, nicht beides. Zeilen für Bereiche, die du nicht brauchst, lässt
du weg. DELETE gibt es nur für Verknüpfungen;
Tickets und Assets kann der Server nicht löschen.

> **Wichtig bei Assets:** Fehlt CREATE für eine Klasse, gelingt die Vorbereitung trotzdem. Erst das
> Anlegen wird abgelehnt und sperrt danach weitere Anlagen dieser Klasse.

> **Notizen brauchen UPDATE am Ticket.** KIX prüft beim Anlegen eines Artikels zusätzlich das
> Änderungsrecht am Ticket. „Nur Notizen“ ist deshalb eine Einstellung im Paketdialog, keine Grenze
> der KIX-Rolle. ([Beleg](development/kix-api-analysis.md#artikelanlage-zusätzliche-rechte-am-übergeordneten-ticket))

## 5. Schreibkonto anlegen

Wie Schritt 3, mit **eigenem** Passwort und **beiden** Rollen:

| Feld | Eintragen |
| --- | --- |
| Login | `example-writer` |
| Rollen | `MCP Lesen` und `MCP Schreiben` |

Zum Schluss in beiden Rollen unter **Zugewiesene Agenten** nachsehen: „MCP Lesen“ hat beide Konten,
„MCP Schreiben“ nur das Schreibkonto.

## Wenn etwas nicht geht

| Beobachtung | Zuerst prüfen |
| --- | --- |
| Anmeldung scheitert | Login, Passwort, Gültigkeit, Zugang „Agentenportal“ |
| Liste liefert 403 | Ressource **und** ihre Zwischenebenen, z. B. `/system/ticket` |
| Liste klappt, ein bestimmtes Objekt nicht | `Base::Ticket` bzw. `Base::Asset` für dieses Team oder diese Klasse |
| Vorbereitung klappt, Schreiben wird abgelehnt | CREATE bzw. UPDATE in „MCP Schreiben“; **nicht wiederholen**, siehe [ungeklärte Vorgänge](approval.md#ungeklärten-vorgang-abschließen) |
| Neue Rechte wirken nicht | alle Rollen des Kontos zusammen ansehen; DENY gewinnt immer |

Ein fehlendes Häkchen nimmt kein Recht weg, das aus einer anderen Rolle kommt. Nur DENY sperrt, und
zwar den ganzen Zugriff auf das Ziel einschließlich Lesen
([KIX-Berechtigungskonzept](https://docs.kixdesk.com/start/de/administration/nutzerverwaltung/rollen-berechtigungen/berechtigungskonzept.html)).

## Was davon erprobt ist

Genau diese beiden Rollen mit Umfang `*` liefen auf einem Testsystem mit KIX 18.38 (31.12.2026):

- **Belegt:** Lesen in allen Bereichen, Assets anlegen und ändern, Verknüpfungen anlegen.
- **Mit diesen Rollen noch nicht geprüft:** Tickets anlegen, Notizen, Status- und Feldänderungen,
  Verknüpfungen entfernen, die engere Variante mit einzelnen Team- und Klassen-IDs.

Die Rollen begrenzen das KIX-Konto. Sie sind kein Beweis, dass Kunden voneinander getrennt sind.

**Weiter:** [Installation unter macOS](installation.md) ·
[Linux oder anderer Client](native-installation.md)

## Alte Rollen aufräumen

Hast du früher mehrere MCP-Rollen angelegt? Ordne beiden Konten erst die neuen Rollen zu und setze
die alten dann auf **ungültig**, statt sie zu löschen. So kannst du zurück.
