# Verknüpfungen anlegen und entfernen (F1)

Opt-in-Modul `link_writes` mit vier Werkzeugen. Es legt genau eine Verknüpfung
Ticket–ConfigItem oder ConfigItem–ConfigItem an oder entfernt genau eine bestehende.
Entwurf und Belege: [F1-Entwurf](superpowers/specs/2026-12-19-link-writes-design.md).

| Werkzeug | Wirkung |
| --- | --- |
| `kix_prepare_link` | Liest beide Objekte und die vorhandenen Links des Quellobjekts, legt einen lokalen Plan an. Kein Schreiben. |
| `kix_create_link` | Nach lokaler Freigabe: frische Prüfung, `POST /links`, Rücklesen per `GET /links/{LinkID}`. |
| `kix_prepare_link_removal` | Liest den Link und beide Objekte, bindet Quelle, Ziel, Typ und LinkID im Plan. |
| `kix_remove_link` | Nach lokaler Freigabe: Link frisch lesen und vergleichen, `DELETE /links/{LinkID}`, Rücklesen muss 404 liefern. |

## Einrichtung

Das Modul erscheint nur mit ausdrücklicher Auswahl, z. B.
`KIX_MCP_MODULES='["tickets","assets","ticket_asset_links","link_writes"]'`.
Schreiben ist zusätzlich in der privaten `.env.write` freizuschalten:

```sh
KIX_WRITE_ENABLED=true
KIX_WRITE_LINKS_ENABLED=true
KIX_WRITE_LINK_TYPES={"Ticket-ConfigItem":["Normal"],"ConfigItem-ConfigItem":["DependsOn"]}
```

Schlüssel sind technische Paare `Quelle-Ziel` (`Ticket-ConfigItem`, `ConfigItem-Ticket`,
`ConfigItem-ConfigItem`), Werte die Typnamen genau wie in KIX. Welche Typen ein Paar
überhaupt zulässt, prüft das Backend zusätzlich selbst (`PossibleTypesList`).
`GET /links/types` wird nicht verwendet, weil die Typauflösung per Name im Backend Einträge
anlegen kann.

## Freigabe

```sh
cd "$HOME/.config/kix-mcp-server"
kix-link-write show --plan-id PLAN_ID
kix-link-write approve --plan-id PLAN_ID --sha256 SHA256
```

Pläne verfallen nach 15 Minuten. Wie bei `kix-write` ist das bewusste Ausführen von
`approve` mit Plan-ID und SHA-256 die Freigabe. Der Writer-Workbench-Helfer und das
Desktop-Paket unterstützen F1 noch nicht.

## Schutz

- Doppelte Verknüpfung zwischen denselben Objekten mit demselben Typ (in beiden Richtungen)
  wird schon in der Vorschau abgelehnt; mehr als 200 vorhandene Links am Quellobjekt
  blockieren, statt unvollständig zu prüfen.
- `DELETE /links/{LinkID}` ist im Backend nicht an ein Objekt gebunden. Vor dem DELETE wird
  der Link deshalb frisch gelesen und mit Quelle, Ziel und Typ des Plans verglichen.
- Unklarer Ausgang (Fehler nach dem Schreibversuch) sperrt das Objektpaar lokal
  (`.kix-mcp-writes/links/pair-*.pending.json`); keine automatische Wiederholung.
- Richtung ist die technische Quelle/Ziel-Orientierung, keine fachliche Bedeutung.

## Rechte des Schreibkontos

Zusätzlich zu den Leserechten auf Tickets und CMDB braucht das Schreibkonto auf der
Ressource `/links` **READ** (Vorschau, Duplikatprüfung, Rücklesen), **CREATE** und
**DELETE**. Am einfachsten als eigene Rolle nur für das Schreibkonto (siehe
[KIX vorbereiten](kix-account-setup.md)); ohne READ scheitert bereits die Vorschau mit
„authentication failed or permission was denied“.

## Nachweis

- Synthetisch: MockTransport, 100 % Coverage.
- Live auf einem Testsystem (KIX 18.38, Linux-Client über STDIO, 19.12.2026): Vorschau
  Ticket→ConfigItem mit Typ `Normal`, lokale Freigabe, `POST /links` liefert `LinkID`,
  Rücklesen über `kix_list_ticket_asset_links` zeigt die Verknüpfung; erneute Vorschau wird
  als Duplikat abgelehnt; Entfernen mit Freigabe, `DELETE` erfolgreich, Rücklesen leer.
  Asset–Asset und veraltete LinkID nur synthetisch.
