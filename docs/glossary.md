# Glossar

| Begriff | Bedeutung |
| --- | --- |
| MCP | Offene Schnittstelle, über die ein KI-Programm wie Claude Werkzeuge anderer Programme benutzt |
| MCP-Client | Das Programm, in dem du schreibst, z. B. Claude Desktop |
| Server | Hier: `kix-mcp-server`. Läuft auf deinem Rechner und spricht mit KIX. Nicht der KIX-Server |
| Werkzeug | Eine einzelne Fähigkeit des Servers, z. B. `kix_search_tickets` |
| STDIO | Der Client startet den Server als lokales Programm und redet direkt mit ihm, ohne Netzwerkport |
| `.mcpb` | Installationsdatei für Claude Desktop |
| Paketdialog | Das Einstellungsformular der Erweiterung in Claude Desktop |
| Ticket-ID, Asset-ID | Interne Zahl in KIX. Nicht die sichtbare Ticket- oder Assetnummer |
| Queue, Team | Dasselbe: Die KIX-Oberfläche sagt Team, die Schnittstelle Queue |
| Artikel | Ein Eintrag im Ticket: Nachricht oder Notiz |
| Asset, ConfigItem | Dasselbe: Die Schnittstelle nennt ein Asset ConfigItem |
| CMDB | Der Teil von KIX, in dem die Assets stehen |
| Klasse | Art eines Assets, z. B. Computer. Bestimmt die Felder |
| Feldpfad | Genaue Bezeichnung eines Assetfelds, z. B. `SectionGeneral.Vendor` |
| Katalog, Auswahlwert | Liste erlaubter Werte eines Felds, z. B. Ja/Nein |
| Einsatzstatus, Vorfallsstatus | Die zwei Status eines Assets, z. B. „Production“ und „Operational“ |
| Verweis | Ein Assetfeld, das auf ein anderes Asset zeigt, z. B. Standort |
| Verknüpfung | Eigene Beziehung zwischen zwei Objekten, z. B. „hängt ab von“ |
| Lesekonto, Schreibkonto | Die zwei technischen KIX-Konten des Servers |
| Vorschlag, Plan | Eine vorbereitete, noch nicht ausgeführte Änderung. Plan-ID ist ihre Kennung |
| SHA-256 | Prüfsumme des Vorschlags. Sie stellt sicher, dass genau das Geprüfte ausgeführt wird |
| Helfer | Das lokale Programm „KIX Freigabe“, in dem du Vorschläge freigibst |
| Ungeklärter Vorgang, `pending` | Eine Änderung, bei der nicht sicher ist, ob KIX sie ausgeführt hat. Sie bleibt gesperrt |
| Quittung | Gespeichertes Ergebnis einer ausgeführten Änderung |
| Betreiber | Die Person, die KIX oder diesen Server verwaltet |
| Betreiberprofil | Datei mit den Schreibregeln, statt sie im Paketdialog einzutragen |
| Modul | Gruppe von Werkzeugen, die man beim nativen Betrieb ein- oder ausschaltet |
| Schema | Liste der Felder einer Assetklasse |
| JSON | Textformat mit Klammern und Anführungszeichen. Zeichengenau übernehmen |
| 403, `forbidden` | KIX oder ein System davor verweigert den Zugriff |
| DENY | Recht in KIX, das den Zugriff ausdrücklich sperrt, auch wenn eine andere Rolle ihn erlaubt |
| Proxy | Zwischenstation vor KIX, die Zugriffe filtern kann |
