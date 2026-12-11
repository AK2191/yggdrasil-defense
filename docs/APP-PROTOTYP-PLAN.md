# App- und Backend-Prototyp: Review und Plan

## Review

### Ziel

Der visuelle Mock wird in eine getrennte native Qt-Quick-App mit lokaler State Machine und einen sicheren Backend-Prototypen überführt. Der Nutzer erlebt Schreiben, bewusste Freigabe, Verarbeitung, Antwort darunter und Fortsetzungsseite.

### Umfang

- **Stage A:** native UI und Mock-Antwort ohne Netzwerk.
- **Stage B:** Backend-Endpunkt mit Mock-Standard und optionalem OpenAI-Adapter.
- Kein Entwickler-Modus, kein SDK-Download, keine Installation und keine Geräteänderung in dieser Aufgabe.

### Offene Gerätedaten

- installierte reMarkable-Software-Version aus `Settings -> Software`;
- für den aktuell geprüften Stand: Software `3.29.1.0` → Code `ferrari` → SDK/OS `6.0.112` → `remarkable-production-image-6.0.112-ferrari-public-x86_64-toolchain.sh`;
- falls das Gerät eine andere Version meldet: passende Zeile der offiziellen SDK-Liste statt dieser Annahme verwenden;
- Linux-x86_64-Entwicklungsumgebung mit passendem Qt/SDK;
- erst nach Sicherung und ausdrücklicher Freigabe: Entwickler-Modus-Status und manuelle Verbindung.

### Risiken

- Die offizielle Dokumentation verlangt für Paper Pro vor Gerätezugriff den Entwickler-Modus; dieser führt zu einem Werksreset und schwächt die Gerätesicherheit.
- Xochitl ist proprietär und versionsabhängig; direkte native Seitenerweiterung ist nicht bestätigt.
- Eine App darf den OpenAI-Schlüssel nie enthalten. Der Backend-Adapter bleibt daher getrennt.
- Platzmangel wird sicher als Fortsetzungsseite behandelt; die Originalseite wird im Prototyp nicht verändert.

### Entscheidung

Umsetzen als nicht-invasiver Quellprototyp. Der Host-Build wird nur versucht, wenn passende Werkzeuge bereits vorhanden sind. Eine fehlende SDK-/Qt-Toolchain blockiert keinen sicheren Quellstand, verhindert aber eine Build- oder Gerätefreigabe.

## Zwei Stufen

### A — Native Paper-Pro-UI mit Mock

`paper-pro-app/` enthält CMake, C++-Controller und Qt-Quick-QML. Der Controller verwendet einen lokalen Timer statt HTTP und stellt keine Zugangsdaten bereit.

### B — Backend/OpenAI

`backend/` enthält einen standardmäßig lokalen Mock-Endpunkt, Request-Validierung, Antwortschema und einen optionalen Responses-API-Adapter. Der Adapter liest `OPENAI_API_KEY` ausschließlich aus der Backend-Umgebung.

## Manuelle Geräteschranke

Die Installation auf dem Paper Pro ist ein eigener, späterer Schritt:

1. Nutzer synchronisiert und sichert alle Notizen.
2. Nutzer bestätigt ausdrücklich, dass der Entwickler-Modus einen Werksreset und eine geschwächte Gerätesicherheit bedeutet.
3. Nutzer liest Software-Version am Gerät ab.
4. Passenden `ferrari`-SDK auf Linux-x86_64 installieren.
5. Erst danach wird ein künstlicher Testbuild manuell installiert.

Keiner dieser Schritte wird durch den Prototyp automatisch ausgeführt.

## Verifizierter offizieller SDK-Stand

Die offizielle SDK-Liste führt für `3.29.1.0` sowohl `ferrari` als auch die x86_64-Datei `remarkable-production-image-6.0.112-ferrari-public-x86_64-toolchain.sh`. Der SDK-Download, eine WSL2-Einrichtung und ein Build wurden in diesem Korrekturlauf ausdrücklich nicht ausgeführt.

Für den späteren E-Ink-Start ist nach erfolgreichem Build der offizielle Qt-Quick-Parameterpfad zu prüfen:

```sh
QT_QUICK_BACKEND=epaper ./remarkable_ai_notebook -platform epaper
```

Unverschlüsseltes Backend-HTTP über WLAN bleibt gesperrt. Außerhalb von Loopback sind Geräte-Token und ein TLS-Reverse-Proxy verpflichtend.

## Remote-Build ohne lokales WSL2

Als Alternative zu Ubuntu/WSL2 auf dem Windows-Rechner steht [`docs/REMOTE-BUILD.md`](REMOTE-BUILD.md) mit [`.github/workflows/build-paper-pro.yml`](../.github/workflows/build-paper-pro.yml) bereit. Der GitHub-Runner verwendet für den aktuell geprüften Zielstand `3.29.1.0 → ferrari → 6.0.112` die x86_64-Toolchain, baut ausschließlich `paper-pro-app` und lädt das Binary als Artifact hoch. Repository-Erstellung, Remote-Verbindung, Push, SDK-Download und Workflow-Ausführung sind Nutzer-/GitHub-Schritte und wurden hier nicht ausgeführt.

## Phase 2: Read-only-Seitenquelle

Der nächste Prototypstand ist in [`PHASE2-SEITENQUELLE.md`](PHASE2-SEITENQUELLE.md) dokumentiert. Die native App besitzt mit `PageSource` jetzt eine getrennte Schnittstelle für Seitendaten. Der Mock-Adapter liefert eine synthetische read-only-Testseite. Der Device-Adapter scannt optional den Xochitl-Root nach `.rm`-Dateien und meldet den neuesten Kandidaten mit Pfad, Größe und Änderungszeit; die Auswahl ist ausdrücklich nur eine Heuristik und keine bestätigte aktuelle UI-Seite. Damit wird keine direkte native Seitenänderung behauptet.

Das Backend-Request-Schema ist für `page_id`, `image/png` als Base64, Layout, Sprache und `request_id` beschrieben und bereits im Mock-Backend validiert. Eine echte App-zu-Backend-Verbindung und eine echte Xochitl-Seitenzuordnung bleiben getrennte nächste Schritte.

Für den nächsten lokalen Testschritt gibt es zusätzlich
[`LOCAL-BACKEND-CHAIN.md`](LOCAL-BACKEND-CHAIN.md) und
[`paper-pro-app/tools/local_backend_chain.py`](../paper-pro-app/tools/local_backend_chain.py).
Die Kette übergibt ausschließlich Parser-Metadaten an einen separaten
`rm_v6_strokes`-Vertrag. Sie bleibt offline, liefert eine deterministische
`mode: "mock"`-Antwort ohne OCR-Behauptung und erzeugt keine native
Seitenänderung. Der `image/png`-Vertrag und der spätere OpenAI-Adapter bleiben
davon getrennt.

## Phase 3: `.rm`-Parser-/Renderer-Proof-of-Concept

Die Format-Recherche, vier öffentliche MIT-Fixtures und der transparente Parser-/Renderer-Vertrag sind in [`PHASE3-RM-PARSER.md`](PHASE3-RM-PARSER.md) dokumentiert. Der lokale Proof of Concept dekodiert den begrenzten v6-Line-Subset mit Punktversion 1/2 und rendert sichere Strokes nach SVG. Layer-, Text-, Tombstone-/CRDT- und Template-Semantik wird nicht stillschweigend interpretiert. Eine spätere Integration in `DevicePageSource` setzt weiterhin einen separaten read-only Gerätetest und eine unabhängige Lizenzprüfung voraus.
