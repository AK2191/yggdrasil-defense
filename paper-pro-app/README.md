# Native Paper-Pro-App-Prototyp

Dieser Ordner enthält die native Qt-Quick-Begleitapp für das reMarkable Paper
Pro. Der [USB-Launcher mit Rückkehr zu Xochitl](../docs/PAPER-PRO-BEGLEITAPP.md)
ist der manuelle Einstieg für den Gerätetest. Die App startet mit der Offline-Demo.

## Zustände

- `Bereit`
- `Seite auswählen`
- `Wird verarbeitet`
- `Antwort verfügbar` mit Layout „Darunter“ oder „Rechts daneben“
- `Fortsetzungsseite`
- `Fehler` mit lokaler Fehlersimulation und Wiederholungsaktion

`Antwort erzeugen → Vorschau starten` zeigt ein strukturiertes Offline-Mock-Ergebnis
im gewählten Layout. Der Build erzeugt das Ergebnis mit dem Python-Adapter und
öffentlichen Testseiten und bindet es ein. Die App liest es zur Laufzeit aus dem
Programm. Die sichtbare Kundentermin-Notiz bleibt eine separate Layout-Demo.

Mit „Seite ohne Linien simulieren“ lässt sich der Leerfall prüfen, mit „Fehler
simulieren“ eine Zeitüberschreitung. „Abbrechen“ ist bei der Auswahl und während
der Verarbeitung sichtbar. Verwerfen und Zurücksetzen entfernen die Vorschau.
Der native Controller-Test läuft im Ferrari-Workflow auf dem Linux-Host.

Der Verarbeitungstimer ist über eine Request-Generation abgesichert. `reset()` invalidiert die laufende Generation; eine verspätete Mock-Antwort darf danach keinen Zustand mehr ändern. Dieser Fall ist als manuelle Controller-Regression zu prüfen: Verarbeitung starten → während der Verarbeitung zurücksetzen → auch nach Ablauf der Mock-Verzögerung muss `Bereit` sichtbar bleiben.

## Phase 2: Seitendatenquelle

`src/PageSource.h/.cpp` trennt die Seitenerfassung vom Controller. `MockPageSource` liefert eine synthetische PNG-Testseite read-only. `DevicePageSource` kann jetzt optional den Root aus `KI_NOTEBOOK_XOCHITL_ROOT` (sonst `/home/root/.local/share/remarkable/xochitl`) rekursiv nach `.rm`-Dateien durchsuchen. Es werden ausschließlich Pfad, Größe und Änderungszeit gelesen; der neueste Kandidat ist ausdrücklich nur eine Heuristik und nicht garantiert die aktuell angezeigte Xochitl-Seite.

In der Launcher-Sitzung kann die QML-Teststeuerung den Geräte-Adapter
ausdrücklich prüfen und anschließend zur Mock-Quelle zurückkehren. Die UI
zeigt Kandidatengröße und Änderungszeit, ohne Dateipfad oder Notizinhalt zu
laden. Das Backend-Schema steht in [`docs/PHASE2-SEITENQUELLE.md`](../docs/PHASE2-SEITENQUELLE.md).

Der hostseitige Vertragstest `tests/test_page_source_contract.py` prüft ohne Qt, Gerät oder Netzwerk die CMake-Verknüpfung, die synthetische PNG-Testquelle, die newest-page-candidate-Heuristik mit temporärer Fixture-Struktur, den Metadaten-only-Schutz und die sichtbaren QML-Umschalter:

```powershell
python -B -m unittest discover -s paper-pro-app/tests -p 'test_*.py'
```

## Phase 3: `.rm`-Parser-/Renderer-Proof-of-Concept

`rm_parser.py` dekodiert den begrenzten, öffentlich reproduzierten v6-Line-Subset (Header, Line-Blocks, Punktversion 1/2) und rendert nur sichere Ink-Strokes nach SVG. Vier öffentliche MIT-Fixtures sowie synthetische Fehlerfälle werden ohne Gerätedateien getestet. Quellen, Lizenzgrenzen und der genaue Unterstützungsumfang stehen in [`docs/PHASE3-RM-PARSER.md`](../docs/PHASE3-RM-PARSER.md). Private Gerätedateien werden nicht verwendet; Layer-, Text- und CRDT-Semantik bleibt ausdrücklich markiert.

Eine ausdrücklich freigegebene lokale Testseite kann über `KI_NOTEBOOK_TEST_PAGE`
oder `--input` an [`tools/render_rm_preview.py`](tools/render_rm_preview.py)
übergeben werden. Das Tool ist getrennt von `DevicePageSource`, schreibt nur eine
angegebene lokale SVG-Datei und bleibt ohne Konfiguration inaktiv.

Die lokale Offline-Kette [`tools/local_backend_chain.py`](tools/local_backend_chain.py)
führt denselben Parser-Stand anschließend in den separaten `rm_v6_strokes`-
Mock-Vertrag. Sie schreibt ein strukturiertes JSON-Ergebnis und optional SVG,
behauptet keine OCR-Erkennung und verwendet weder Netzwerk noch API-Schlüssel.
Details und Fehler-/Abbruchsimulationen stehen in
[`docs/LOCAL-BACKEND-CHAIN.md`](../docs/LOCAL-BACKEND-CHAIN.md).

## Build-Voraussetzungen

Die offizielle reMarkable-Dokumentation verlangt für eine grafische Qt-Quick-Anwendung einen Linux-Entwicklungsrechner, eine reine Qt-Quick-Anwendung und den exakt passenden Paper-Pro-SDK/OS-Versionsstand. Für den aktuell geprüften Zielstand gilt: Software `3.29.1.0` → Paper-Pro-Code `ferrari` → SDK/OS `6.0.112` → `remarkable-production-image-6.0.112-ferrari-public-x86_64-toolchain.sh`. Diese Zuordnung gilt nur, wenn das Gerät tatsächlich `3.29.1.0` meldet; sonst muss die passende Zeile der offiziellen SDK-Liste gewählt werden. Die offizielle Liste bietet für diesen Stand auch eine aarch64-Hostvariante; hier ist x86_64 der geplante WSL2-/Linux-Host.

1. Auf dem Gerät nur ablesen: `Settings -> Software` und die installierte Software-Version notieren.
2. Den dazugehörigen `ferrari`-SDK aus dem offiziellen Developer Portal auswählen.
3. SDK, Qt-Buildumgebung und Python 3.10+ auf einem Linux-x86_64-Host bereitstellen.
4. Die SDK-Umgebung in einer Shell aktivieren und aus diesem Verzeichnis bauen:

   ```sh
   cmake -S . -B build
   cmake --build build
   ```

In der aktuellen Windows-Arbeitsumgebung sind CMake, Qt/QMake und der Paper-Pro-SDK nicht vorhanden; daher wurde kein Host-Build behauptet oder durchgeführt.

Der offizielle E-Ink-Start ist SDK-/Geräteabhängig und wird erst nach einem erfolgreichen Build manuell geprüft:

```sh
QT_QUICK_BACKEND=epaper ./remarkable_ai_notebook -platform epaper
```

Dieser Befehl wurde in diesem Korrekturlauf nicht ausgeführt.

## Gerätesicherheit

Der Entwickler-Modus wird hier weder aktiviert noch automatisiert vorbereitet. Laut offizieller Dokumentation führt das Aktivieren auf dem Paper Pro zu einem Werksreset, schwächt die Gerätesicherheit und ermöglicht SSH. Vor einer späteren manuellen Installation sind Synchronisierung/Backup und eine erneute ausdrückliche Bestätigung erforderlich.

## Quellen

- https://developer.remarkable.com/documentation/sdk
- https://developer.remarkable.com/links
- https://developer.remarkable.com/documentation/qt_epaper
- https://developer.remarkable.com/documentation/developer-mode
