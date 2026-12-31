# Entwickler-Werkzeugkasten

Ein Entwicklermodus soll Arbeit erleichtern: **Beispieldaten erzeugen, Daten gezielt
übertragen und Kundenanpassungen sauber planen.** Er soll keine Rechte herbeischalten.
Deshalb empfehlen wir einen getrennten CLI-Werkzeugkasten neben dem Recherche-Server.

## Was heute schon vorhanden ist

| Aufgabe | Vorhandener Baustein | Grenze |
| --- | --- | --- |
| Einzelne Änderungen planen | Ticket-/Asset-Prepare und lokale `show`-/`approve`-CLI | Eigene Schalter/Profile; Freigabe an Inhalt, Ziel und Frist gebunden |
| CMDB-Profil und Einrichtung prüfen | `kix-cmdb check-profile` und `check-setup` | Prüft Regeln und Zugang, überträgt keine Daten |
| Tools und Leserprofile auswählen | Module und private Recherchekontexte | Konfiguration, keine Sandbox und kein Nachweis von KIX-Tenantrechten |

Erste Orientierung ohne Netzwerkzugriff:

```sh
uv run --frozen kix-write --help
uv run --frozen kix-asset-write --help
uv run --frozen kix-cmdb --help
```

Keine IDs aus Beispielen blind übernehmen. Der Werkzeugkasten wird getrennt vom Desktop-Paket
konfiguriert. Der frühere Testdatengenerator und der CMDB-Import wurden nach 0.41 entfernt.

## Nächster Entwurf: drei klar begrenzte Arbeitswege

Die folgenden Teile sind **geplant, noch nicht als allgemeine Funktionen implementiert**.

### 1. Beispieldaten

Ein benannter Datensatz beschreibt synthetische Tickets, Assets und Beziehungen.
Zuerst offline erzeugen und validieren, dann den konkreten Zielplan prüfen und begrenzt
anwenden. Ein Manifest hält erwartete Objekte und erhaltene IDs fest. Kein „alles zurücksetzen“
und keine automatische Reparatur nach unklarem Schreibausgang.

### 2. Gezielte Imports und Exports

Pro Objektbereich ein versionierter neutraler Vertrag: erlaubte Felder, Datentypen,
Herkunft, technische Zielbindung und eindeutige Identitätsregeln. Export als begrenzte,
ausdrückliche Projektion mit Pagination-/Berechtigungshinweisen. Import zunächst als
Validierung und Delta-Vorschau; nur ausdrücklich ausgewählte Änderungen anwenden.

**Gegenargument:** Ein universeller Importer klingt bequem, versteckt aber Zuordnungsfehler,
personenbezogene Daten und überschreibende Defaults. Deshalb zuerst eine schmale Strecke
mit guter Vorschau, später weitere Adapter. CSV, ERP, Monitoring oder Analyseberichte
sollen Formate liefern können, ohne den Kern auf eines dieser Systeme festzulegen.

### 3. Individuelle Kundenanpassungen

Profile dokumentieren KIX-Version, verfügbare Klassen/Felder, erlaubte Operationen und
Fähigkeitsgrenzen. Ein Erweiterungsleitfaden und synthetische Vertragstests helfen beim
neuen Modul. Individuelle Mappings und Integrationslogik bleiben in eigenen Adaptern;
keine Skriptausführung aus einem Tickettext oder einer Klassendefinition.

Für Kundenumgebungen muss zusätzlich die tatsächliche KIX-Sichtbarkeit geprüft werden.
Ein gleichlautender Objektname oder eine gleiche numerische ID verbindet keine Systeme.
Konflikte brauchen nachvollziehbare Entscheidungen, keine kreative Datenharmonisierung.

## Umsetzungsempfehlung

Zuerst einen neutralen Export-/Importvertrag für **einen** vereinbarten Objektbereich
festlegen und vollständig offline testen. Danach Vorschau und bestehende Freigabeabläufe
verbinden. Weitere Generatoren und Adapter folgen einzeln. Ein globales
`KIX_DEVELOPER_MODE=true`, das Sicherheitsregeln aufweicht, ist nicht vorgesehen.

Diese Reihenfolge ist unabhängig davon, ob der spätere Aufrufer ein Audit-Skill,
Prometheus, Ansible, Terraform, kivitendo oder eine ganz andere Anwendung ist.
