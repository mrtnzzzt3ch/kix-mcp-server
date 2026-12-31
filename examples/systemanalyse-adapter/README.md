# Optionaler Legacy-YAML-Adapter

Eigenes Kompatibilitätsbeispiel0.1.6 für kix-mcp-server0.24–0.28. Kein Teil des Corewheel,
keine Implementierung der externen Audit-/Systemanalyse-Skills, keine KIX-/Netzwerkzugriffe.
Die unverändert begrenzte Konvertierung von CI-YAML zu Legacy-Manifest1 wird ausschließlich
vom bestehenden Host-CLI aufgerufen. Kernvertrag und Migration: ../../docs/development/source-neutrality.md.

Abhängigkeiten: passender Host und PyYAML. Entwickler installieren es über die gemeinsame
Dev-Gruppe; normale Core-Installationen benötigen es nicht. Separater Build am Repositoryroot:
`uv build --package kix-systemanalyse-adapter`. Installation/Fehlergrenzen und historische
Datenformate stehen im Migrationsdokument; Apache-2.0 gilt auch für dieses Beispiel (siehe LICENSE).
