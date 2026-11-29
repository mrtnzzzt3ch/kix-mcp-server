# Getrennte Recherchekontexte0.26

Nutzer hat nächste Etappe Organisationen/Kontakte/Kundenkontexte freigegeben. Produkt bleibt
allgemein; keine ERP-/Collector-/Scanintegration, neuen KIX-Routen oder Live-Operationen.
Autonomer Arbeitsmodus: Routine-Spec/Planfreigabeschleifen entfallen; vorhandene Freigaben
werden nicht auf Geschäftsschreiboperationen oder neue Rollen übertragen.

## Prozesskontext

Opt-in KIX_MCP_CONTEXT_DIR im Prozessenvironment. Unset: Legacybetrieb unverändert.
Gesetzt: absoluter vorhandener privater0700-Ordner, aktueller Benutzer, keine Symlinkkomponente;
Basename als technischer Kontext-Identifier [a-z0-9][a-z0-9_-]{0,63}. Keine freie Auswahl über
MCP-Argumente und kein Kontextwechsel laufender Server. Erste Nutzung bindet immutable
Auswahl pro Prozess (lru_cache); separate Prozesse für getrennte Sicherheitskontexte.
Kein chdir, keine Verzeichnisanlage oder Dateimigration. Auswahlfehler redigiert, main STDERR/
Exit2 vor Transport. Start/server_info prüfen ausschließlich Verzeichnismetadaten, keine Secrets.
server_info ergänzt nur im aktiven Modus context={context_id,mode:research,business_writes:blocked};
sonst Serialisierung unverändert. Keine Pfade/URLs/Logins/Secrets oder behauptete Kundenrechte.

## Lazy Reader-Konfiguration

Aktiver Kontext verwendet ausschließlich dessen reader.env (UTF8, max65536 Bytes,0600,
aktueller Benutzer, keine Symlinks/anderen Dateitypen). Pro Settingsabruf Metadaten frisch
prüfen, private Bytes über vorhandenen read_private-Descriptor lesen. Keine Interpolation,
Prozess-/CWD-.env-/init-Argument-/Secretfile-Fallbacks. Nur KIX_BASE_URL/USERNAME/PASSWORD/TIMEOUT,
KIX_ASSET_FIELDS und KIX_CONTACT_EMAIL_ENABLED; doppelte/unbekannte/fehlende-Zuweisungs-/
Syntaxfehler kontrolliert ablehnen. Voraussetzungen und Profile begrenzen, kein Rohfehler.

Gemeinsame ContextSettings-Basis: ohne Kontext alte Settingsinitialisierung unverändert;
aktiv nur eigener EnvSettingsSource auf explizit geparsten Dateiwerten, danach BaseModel-
Validierung. Kein settings_customise_sources-Hook: BaseSettings konstruiert DotEnvquellen
bereits vor dessen Aufruf und würde CWD-Dateien unnötig öffnen. Keine
geerbten env-Werte oder DotEnv-Reopens. python-dotenv parse_stream nutzt bestehendes Package,
neu als direkte Abhängigkeit>=1.2.4,<2 deklariert; keine neue transitive Paketmenge. Parser-
Bindings explizit prüfen, nicht dotenv_values-Interpolation/Logausgaben übernehmen.
Zulässige Readerprefixe KIX_,KIX_ASSET_,KIX_CONTACT_. Direkte init-Feldwerte aktiv verbieten,
auch andere _env_file dürfen keinen Kontextwechsel bewirken. Optionen sind kein SDK-
Sandboxing gegen beliebigen Python-/Shellcode. Änderungen innerhalb reader.env durch lokalen
Betreiber bleiben lazy wirksam; Kontextlabel ist kein kryptographischer Ziel-/Kundennachweis.

## Konservative Operationsgrenze

Alle Writer-/Seed-Settings und -Switches verwenden dieselbe Basis. Im aktiven Recherchemodus
KIX_WRITE_/KIX_SEED_ vor Credential-/Datei-/Authzugriff blockieren, auch bei geerbten enabled-
Flags. Bisherige Write-Profile/Plans/Approvals/Pending bleiben unverändert; keine neuen
Stateverzeichnisse oder Verlagerung, die unklare Writes umgehen könnte. Legacymodus weiter
wie vorher geschützt. Offline-Seedplanung darf unverändert bleiben, Apply ist gesperrt.
FAQ-Artikel und Anhangsmetadaten aktiv ebenfalls vor Auth gesperrt, unabhängig von Flags,
wegen bekannter GET-Migrationen. FAQ-Kategorien/connection weiterhin zulässig. Auth/Logout
bleiben Session-Nebenwirkungen, keine globale NoWrite-Garantie oder Tenantisolation.

## Kundenbeziehungen und Nachweis

Synthetische MCP-Abläufe mit zwei getrennten Profilen, gleichen Objekt-IDs, verschiedenen
Konten/Konfigurationsdateien und ignorierten geerbten Credentials/Feldfreigaben. Ticketorg,
Kontaktprimärorg und zusätzliche Mitgliedschaften getrennt;403/404 unavailable,401 Abbruch,
keine Mitgliedschaft aus Ticketzuordnung/Namen oder Assetkundenbindung erfinden. Kontext
plus API-Ziel/ID gemeinsam als Herkunft behandeln; OrganisationID-Filter bleibt Suchfilter.
Keine echten Kundendaten/Accounts/Änderungen; reale KIX-Rechte und unabhängige Start-/Pro-
Kundenkonstellationen bleiben ungeprüft. Fremdkontext nicht im Modell/Tool wählbar.

## Abschluss

Tests rot vor Implementierung, Config-/Privacy-/Fallback-/Frozen-/Write-/Gate-/MCP-/STDIO-
Grenzen, Legacy-Digests/Default39 erhalten; vollständige100%-Coverage/Builds/Runtimechecks.
Unabhängiges Review und Version0.26.0 Commit/main/tag/push/CI/Nachtrag. Beispielpaket0.1.2
nur Hostkompatibilität bis<0.27, kein YAML-Codewechsel. Installation/MCPB folgt separat.
