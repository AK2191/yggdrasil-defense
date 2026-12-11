# Phase 2: Read-only-Seitenquelle und Backend-Grenze

## Review-Ergebnis

Ziel dieser Phase ist, die native App so vorzubereiten, dass sie eine aktuelle Seite read-only erfassen, ein definiertes Backend-Request-Schema verwenden und eine strukturierte Antwort anzeigen kann. Die Original-Xochitl-App und Originalnotizen dürfen dabei nicht überschrieben werden.

Die offizielle reMarkable-Dokumentation beschreibt Xochitl als proprietär und versionsabhängig. Dokumente liegen unter `/home/root/.local/share/remarkable/xochitl`; daraus folgt aber keine unterstützte API für die aktuell ausgewählte Seite. Die direkte Seitenerfassung ist deshalb noch nicht belastbar implementiert.

## Entwicklungsstand

In `paper-pro-app/src/PageSource.h/.cpp` gibt es jetzt eine klare read-only-Abstraktion:

- `PageSource`: gemeinsamer Vertrag `mode()` und `readCurrentPage()`;
- `MockPageSource`: liefert eine synthetische, gültige PNG-Testseite mit `originalReadOnly=true`;
- `DevicePageSource`: scannt optional den konfigurierten Root read-only nach `.rm`-Dateien und liefert nur Pfad, Größe und Änderungszeit des neuesten Kandidaten.

Der `AppController` verwendet standardmäßig die Mock-Quelle. Die QML-Teststeuerung kann zwischen Mock-Quelle und Geräte-Adapter umschalten. Der Root kann über `KI_NOTEBOOK_XOCHITL_ROOT` konfiguriert werden; ohne diese Variable wird der offizielle Xochitl-Pfad als Standard verwendet. Beim Scan werden keine Seitendateien geöffnet oder gelesen.

Die Auswahl heißt sichtbar `Newest page candidate` und ist ausdrücklich eine Heuristik. Sie beweist nicht, welche Seite gerade in Xochitl geöffnet ist. Weil der `.rm`-Inhalt noch nicht dekodiert wird, erzeugt die App aus einem Device-Kandidaten bewusst keine KI-Antwort.

## Backend-Request-Schema

Die spätere App-zu-Backend-Grenze ist weiterhin:

```json
{
  "request_id": "request-reference",
  "page_id": "page-12",
  "image": {
    "content_type": "image/png",
    "base64": "<read-only-page-image>"
  },
  "layout": {
    "preferred": "append_below",
    "continuation_allowed": true
  },
  "language_hint": "de",
  "retention": "request_only"
}
```

Das Backend validiert Dateityp, Base64-Inhalt, Seitennummer, Layout und Wiederholungs-ID. Im aktuellen Stand bleibt es im Mock-Modus; die App enthält weder HTTP-Logik noch einen OpenAI-Schlüssel.

## Was ist tatsächlich implementiert?

| Bereich | Status |
|---|---|
| Native Mock-Seite read-only | implementiert |
| Strukturierter PageSource-Vertrag | implementiert |
| Read-only-Scan von `.rm`-Kandidaten | implementiert |
| Sichtbarer Geräte-Adapter-Fehler | implementiert |
| Backend-Request- und Antwortschema | implementiert und getestet |
| Aktuell ausgewählte Xochitl-Seite sicher zuordnen | offen; newest-page-candidate-Heuristik |
| Verbindung App → Backend | vorbereitet, noch nicht in der App aktiviert |
| OpenAI-Live-Aufruf | bewusst nicht aktiviert |
| Schreiben in Xochitl oder Originalseite | nicht implementiert |

## Technischer Blocker

Die App erhält aus Xochitl nicht automatisch die Information, welche Seite der Nutzer gerade geöffnet hat. Die binären Seitendateien im Xochitl-Verzeichnis sind keine bestätigte öffentliche Integrationsschnittstelle. Der aktuelle Scan wählt nur nach mtime den neuesten `.rm`-Kandidaten. Ein späterer Device-Adapter braucht deshalb einen isolierten, read-only Proof of Concept mit einer gesicherten Testnotiz und einer verifizierten Parser-/Exportstrategie.

Bei der manuellen Bestandsaufnahme am 11.12.2026 wurde ein `.rm`-Kandidat mit 424 Bytes und Änderungszeit 22:27 gefunden; weitere Kandidaten waren vorhanden. Xochitl wurde danach wieder gestartet. Es wurden keine Dateien geöffnet, verändert oder übertragen. Diese Beobachtung bestätigt die Existenz realer Kandidaten, nicht deren Zuordnung zur aktuell angezeigten Seite.

## Optionale manuelle Read-only-Beobachtung

Diese Befehle sind nur für einen späteren, ausdrücklich freigegebenen manuellen Test gedacht. Sie werden von Codex nicht ausgeführt. Vorher gelten Backup, Synchronisierung und die bekannte Entwickler-Modus-Schranke. Die Befehle lesen nur Version und Dateinamen; sie stoppen Xochitl nicht, schreiben nichts und öffnen keine Seitendatei:

```sh
ssh root@10.11.99.1 'cat /etc/os-release; printf "\nXochitl files:\n"; find /home/root/.local/share/remarkable/xochitl -maxdepth 2 -type f -printf "%p\n" | head -40'
```

Das Ergebnis beweist noch nicht, welche Datei der aktuell angezeigten Seite entspricht. Es dient ausschließlich der Bestandsaufnahme. Kein `systemctl stop xochitl`, kein Remount von `/`, kein Verschieben/Löschen und kein Start einer eigenen App ist Teil dieser Phase.

## Nächster sicherer technischer Schritt

Zuerst einen read-only Export oder eine offiziell nachvollziehbare Seitenreferenz ermitteln. Erst wenn die Zuordnung `aktuelle UI-Seite → Seitendaten` reproduzierbar ist, wird ein Parser-/Backend-Schritt geplant. Bis dahin bleibt `MockPageSource` der einzige automatisch antwortfähige Adapter und Variante C (Fortsetzungsseite) der sichere Renderer-Fallback.

