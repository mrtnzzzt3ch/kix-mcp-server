# Plan: Linux-Betreiberabnahme (Entwurf 17.12.2026)

**Stand 19.12.2026:** L2 abgeschlossen
([Nachweis](../../development/integration-validation.md#linux-betreiberabnahme-l2-19122026));
Entscheidung 1: neue Wegwerf-VM. L1 entfällt als eigener Lauf (durch L2 abgedeckt).
Abweichungen: Passwort per SSH eingefügt statt an der seriellen Konsole getippt;
`kix-write approve` statt **ja**-Abfrage. L3 offen.

Ziel aus der [Roadmap](../../../ROADMAP.md): Erstinstallation ohne Dev-Paket, echte
STDIO-Discovery und Tool-Aufrufe sowie eine unabhängige CLI-Freigabe unter **Linux**
praktisch nachweisen, getrennt von der vorhandenen Ubuntu-CI. Die Bedienung übernimmt
weitgehend Claude über Browser- bzw. Computer-Use-Werkzeuge. Beim Betreiber bleiben nur
Schritte, die nicht delegiert werden dürfen: Passwörter eintippen, Schreibfreigaben mit
**ja** bestätigen und Entscheidungen treffen.

## Stufen

| Stufe | Umgebung | Inhalt | Betreiberanteil |
|---|---|---|---|
| L1 | vorhandene Linux-VM der Claude-Desktop-Arbeitsumgebung (Ubuntu 22.04, aarch64) | Installation ohne Dev-Paket aus Release-Tag, `kix-cmdb check-setup` offline, STDIO-Discovery, synthetische CLI-Freigabe | keiner |
| L2 | eigene Test-VM auf Proxmox (Ubuntu 24.04, x86_64, kein Produktivdienst) | wie L1, zusätzlich `check-setup --live`, Lesewerkzeuge, ein Schreibvorgang mit Freigabe über `kix-write`/`kix-asset-write` | Lesepasswort einmal eintippen, Schreibfreigabe mit **ja** |
| L3 | L2 mit realem MCP-Client | Discovery und Aufrufe aus einem echten Client statt Testskript | Anmeldung am Client, falls nötig |
| L4 (später) | lokales Modell | Client mit Ollama-Modell auf dem MacBook (z. B. über Nod oder einen MCP-fähigen Ollama-Client) | Modellauswahl |

### L1 – sofort möglich

1. Release-Tag auschecken, `uv sync --locked --no-dev`.
2. `kix-cmdb check-setup` ohne `--live`: lokaler Start über echtes STDIO.
3. Discovery mit Standardauswahl und mit `KIX_MCP_MODULES`, darunter `asset_links`.
4. Synthetischer Freigabeablauf mit lokalem Mock: prepare → `kix-write show` → approve → execute.
5. Ergebnis im [Integrationsnachweis](../../development/integration-validation.md) als „Linux L1“ eintragen.

Grenze: Die VM erreicht das Netz nur über einen HTTP-Proxy. Der Client setzt
`trust_env=False`, daher ist dort kein Live-KIX möglich (siehe Live-Test 17.12.2026).

### L2 – eigene Test-VM

- Infrastrukturänderung zuerst als Change im Infrastruktur-Repo (Entwurf) beschreiben:
  VM-Größe (2 vCPU, 4 GB RAM, 20 GB), Netz im LAN, kein Dienst nach außen, Löschung nach
  Abnahme oder als dauerhafte Linux-Abnahmemaschine behalten (Entscheidung offen).
- Bedienung bevorzugt über die serielle Konsole (xterm.js bzw. `qm terminal`) statt über
  noVNC: noVNC überträgt Tastencodes, bei abweichendem Tastaturlayout entstehen falsche
  Sonderzeichen (`|`, `~`, `/`). Claude tippt die Befehle, der Betreiber tippt nur das
  Passwort in die private `.env`.
- Ablauf wie L1, dann `check-setup --live`, ausgewählte Lesewerkzeuge, ein Notiz- oder
  Asset-Testvorgang auf dem Testsystem mit lokaler CLI-Freigabe durch den Betreiber.

### L3 – realer Client

Kandidaten, jeweils nur nach Prüfung der aktuellen Dokumentation:

- Claude Code unter Linux mit lokal eingetragenem STDIO-Server.
- Ein allgemeiner MCP-Client, der Ollama-Modelle nutzt. Er bildet zugleich die Brücke zu L4.

## Gegenargumente und Risiken (Advocatus Diaboli)

- *L1 ist keine echte Betreiberumgebung:* Die Arbeitsumgebung ist vorkonfiguriert und
  proxygebunden. L1 belegt Installation und STDIO, aber nicht den Live-Betrieb. Deshalb
  bleibt L2 nötig.
- *Eigene VM nur für einen Test:* Sie kostet Ressourcen im Cluster, und der RAM ist knapp.
  Alternative: eine vorhandene, unkritische Linux-VM verwenden. Dagegen spricht, dass dort
  Nebenwirkungen auf andere Dienste möglich sind. Empfehlung: kleine Wegwerf-VM, nach
  der Abnahme löschen.
- *Computer-Use im Mac-Terminal ist nicht möglich:* Terminals sind nur klickbar. Die
  Bedienung läuft daher über die Proxmox-Weboberfläche im Browser, nicht über das
  Mac-Terminal.
- *Ein Passwort in der Konsole bleibt Betreiberschritt:* Claude tippt keine Zugangsdaten.
- *Proxy-Option:* Eine abgeschaltete Option würde L1 live ermöglichen, vergrößert aber die
  Angriffsfläche (Proxy sieht den gesamten Verkehr). Sie ist für L2 nicht nötig.
- *Lokale Modelle (L4):* Kleine Modelle rufen Werkzeuge weniger zuverlässig auf. Erst
  lesende Module freigeben (z. B. `KIX_MCP_MODULES=["connection","tickets","assets"]`),
  Schreibfunktionen bleiben durch die lokale Freigabe geschützt.

## Offene Entscheidungen

1. L2: neue Wegwerf-VM (empfohlen) oder vorhandene Linux-VM.
2. L3: welcher Client zuerst.
3. Proxy-Option: ja (abgeschaltet als Standard) oder nein.
