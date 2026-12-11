# Phase 2: Read-only-Seitenquelle und Backend-Grenze

## Review-Ergebnis

Ziel dieser Phase ist, die native App so vorzubereiten, dass sie eine aktuelle Seite read-only erfassen, ein definiertes Backend-Request-Schema verwenden und eine strukturierte Antwort anzeigen kann. Die Original-Xochitl-App und Originalnotizen dürfen dabei nicht überschrieben werden.

Die offizielle reMarkable-Dokumentation beschreibt Xochitl als proprietär und versionsabhängig. Dokumente liegen unter `/home/root/.local/share/remarkable/xochitl`; daraus folgt aber keine unterstützte API für die aktuell ausgewählte Seite. Die direkte Seitenerfassung ist deshalb noch nicht belastbar implementiert.

## Entwicklungsstand

In `paper-pro-app/src/PageSource.h/.cpp` gibt es jetzt eine klare read-only-Abstraktion:

- `PageSource`: gemeinsamer Vertrag `mode()` und `readCurrentPage()`;
- `MockPageSource`: liefert eine synthetische, gültige PNG-Testseite mit `originalReadOnly=true`;
- `DevicePageSource`: führt keinen Dateizugriff aus und liefert stattdessen den expliziten Status `device_page_source_unavailable`.

Der `AppController` verwendet standardmäßig die Mock-Quelle. Die QML-Teststeuerung kann zwischen Mock-Quelle und Geräte-Adapter umschalten. Beim Geräte-Adapter wird ein sichtbarer Fehler angezeigt; es findet kein Zugriff auf Xochitl und keine Änderung an Notizen statt.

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
| Sichtbarer Geräte-Adapter-Fehler | implementiert |
| Backend-Request- und Antwortschema | implementiert und getestet |
| Aktuell ausgewählte Xochitl-Seite auslesen | offen; kein belastbarer Adapter |
| Verbindung App → Backend | vorbereitet, noch nicht in der App aktiviert |
| OpenAI-Live-Aufruf | bewusst nicht aktiviert |
| Schreiben in Xochitl oder Originalseite | nicht implementiert |

## Technischer Blocker

Die App erhält aus Xochitl nicht automatisch die Information, welche Seite der Nutzer gerade geöffnet hat. Die binären Seitendateien im Xochitl-Verzeichnis sind keine bestätigte öffentliche Integrationsschnittstelle. Ein späterer Device-Adapter braucht deshalb zunächst einen isolierten, read-only Proof of Concept mit einer gesicherten Testnotiz und einer verifizierten Parser-/Exportstrategie.

## Optionale manuelle Read-only-Beobachtung

Diese Befehle sind nur für einen späteren, ausdrücklich freigegebenen manuellen Test gedacht. Sie werden von Codex nicht ausgeführt. Vorher gelten Backup, Synchronisierung und die bekannte Entwickler-Modus-Schranke. Die Befehle lesen nur Version und Dateinamen; sie stoppen Xochitl nicht, schreiben nichts und öffnen keine Seitendatei:

```sh
ssh root@10.11.99.1 'cat /etc/os-release; printf "\nXochitl files:\n"; find /home/root/.local/share/remarkable/xochitl -maxdepth 2 -type f -printf "%p\n" | head -40'
```

Das Ergebnis beweist noch nicht, welche Datei der aktuell angezeigten Seite entspricht. Es dient ausschließlich der Bestandsaufnahme. Kein `systemctl stop xochitl`, kein Remount von `/`, kein Verschieben/Löschen und kein Start einer eigenen App ist Teil dieser Phase.

## Nächster sicherer technischer Schritt

Zuerst einen read-only Export oder eine offiziell nachvollziehbare Seitenreferenz ermitteln. Erst wenn die Zuordnung `aktuelle UI-Seite → Seitendaten` reproduzierbar ist, wird ein separater Device-Adapter geplant. Bis dahin bleibt `MockPageSource` der einzige automatisch verwendete Adapter und Variante C (Fortsetzungsseite) der sichere Renderer-Fallback.

