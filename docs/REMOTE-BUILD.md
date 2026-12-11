# Remote-Build mit GitHub Actions

Der native Paper-Pro-Quellstand kann ohne Ubuntu-/WSL2-Installation auf dem Windows-Rechner über GitHub Actions gebaut werden. Der Workflow ist [`build-paper-pro.yml`](../.github/workflows/build-paper-pro.yml).

## Ziel und feste SDK-Zuordnung

Der Workflow verwendet einen Linux-x86_64-Runner und die offizielle, fest eingetragene SDK-URL:

```text
Software: 3.29.1.0
Paper-Pro-Code: ferrari
SDK/OS: 6.0.112
Datei: remarkable-production-image-6.0.112-ferrari-public-x86_64-toolchain.sh
URL: https://storage.googleapis.com/remarkable-codex-toolchain/3.29.1.0/remarkable-production-image-6.0.112-ferrari-public-x86_64-toolchain.sh
```

Die Zuordnung stammt aus der offiziellen [SDK-Liste](https://developer.remarkable.com/links). Wenn das Gerät eine andere Software-Version meldet, muss die Workflow-Version vor dem Ausführen angepasst und erneut geprüft werden.

## Einrichtung durch den Nutzer

1. Ein privates GitHub-Repository auswählen oder erstellen.
2. Den Projektstand einschließlich `.github/workflows/build-paper-pro.yml` dorthin pushen.
3. Im Repository unter **Actions** den Workflow prüfen.
4. Den Workflow über **Run workflow** manuell starten. Zusätzlich läuft er bei Änderungen unter `paper-pro-app/` oder an der Workflowdatei.
5. Nach erfolgreichem Lauf das Artifact `paper-pro-app-ferrari-<commit>` herunterladen.

Es wurde in diesem Arbeitsschritt kein GitHub-Repository erstellt, keine Remote-Verbindung eingerichtet und nichts gepusht.

## Was der Workflow macht

- läuft auf `ubuntu-24.04`;
- installiert nur Host-Buildwerkzeuge (`cmake`, `ninja`, Compiler, `curl`, `file`, `pkg-config`, `python3`);
- lädt die fest eingetragene SDK-URL mit `curl --fail` und Wiederholung;
- prüft HTTP-Erfolg und eine nichtleere SDK-Datei;
- installiert das SDK nur temporär unter `$HOME/.cache/remarkable` im Runner-Home und aktiviert dessen `environment-setup-*`-Datei;
- konfiguriert und baut `paper-pro-app` mit CMake/Ninja;
- lädt nur das native App-Binary, README und ein Build-Manifest als Artifact hoch.

Der SDK-Download wird absichtlich nicht gecacht: Die URL ist fest gepinnt, der Download wird bei jedem Lauf auf HTTP-Erfolg und Nichtleere geprüft, und es wird kein veralteter SDK-Cache als gültig angenommen. Ein späterer Cache sollte erst mit einer offiziell veröffentlichten SHA-256-Prüfsumme eingeführt werden.

## Fehler- und Lizenzgrenzen

- Download-, HTTP-, Datei- oder SDK-Installerfehler beenden den Workflow.
- Die SDK-Installation kann eine Lizenz-/Bestätigungsabfrage enthalten; der Workflow beantwortet die erwartete Installer-Bestätigung nicht-interaktiv. Ändert sich der Installer oder die Lizenzabfrage, muss der Lauf sichtbar fehlschlagen und geprüft werden.
- Der Build setzt voraus, dass die SDK-`environment-setup-*`-Datei Cross-Compiler und Qt6-CMake-Pakete korrekt in die Umgebung einträgt. Andernfalls bricht `cmake` mit einem sichtbaren Konfigurationsfehler ab.
- Artifact-Retention beträgt 14 Tage; das SDK selbst wird nicht als Artifact hochgeladen.

## Sicherheitsgrenzen

- keine OpenAI-Anfrage;
- kein `OPENAI_API_KEY` und keine GitHub-Secrets erforderlich;
- keine privaten Notizinhalte;
- keine SSH-/USB-Geräteverbindung;
- kein Entwickler-Modus, kein Reset und keine Paper-Pro-Installation;
- das Artifact ist ein Build-Ergebnis, kein automatisches Geräte-Update.

Die offizielle Qt-Quick-E-Ink-Ausführung (`QT_QUICK_BACKEND=epaper ... -platform epaper`) bleibt ein späterer manueller Gerätetest und wird im Workflow nicht ausgeführt.
