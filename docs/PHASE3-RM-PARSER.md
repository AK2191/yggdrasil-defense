# Phase 3: `.rm`-Format und Parser-/Renderer-Proof-of-Concept

## Review und Recherche

Die offizielle reMarkable-Dokumentation beschreibt Xochitl und den Speicherort der Dokumente, veröffentlicht aber keine `.rm`-Binärspezifikation. Xochitl ist proprietär und versionsabhängig. Die öffentliche Forschung der Community beschreibt `.rm`-Dateien als binäre „lines“-Szenen; für v6 wird ein 43-Byte-Header mit dem Präfix `reMarkable .lines file, version=6` und anschließendem getaggtem Block-/CRDT-Payload beschrieben.

Die folgenden öffentlichen Projekte wurden nur als Referenz geprüft:

- [`ricklupton/rmc`](https://github.com/ricklupton/rmc): MIT-lizenziertes Werkzeug für Konvertierung von `.rm` v6; zeigt auch bekannte Einschränkungen bei Textboxen.
- [`Scratchydisk/remarkable-rm`](https://github.com/Scratchydisk/remarkable-rm): MIT-lizenzierter Parser/Renderer mit v5/v6-Unterstützung und SVG-Ausgabe; dokumentiert zusätzlich Paper-Pro-Farb- und Textbesonderheiten.
- [`alexgorbatchev/go-rmscene`](https://github.com/alexgorbatchev/go-rmscene): MIT-lizenzierte Referenz für v6-Block-/Stroke-Modelle und SVG-Rendering.
- [`remarkable_rm` auf docs.rs](https://docs.rs/remarkable-rm/latest/remarkable_rm/): öffentlich dokumentierter Rust-Parser/Renderer; wurde nicht als Projektabhängigkeit übernommen.

Keine dieser Quellen ist eine offizielle reMarkable-Kompatibilitätsgarantie für Paper Pro Software `3.29.1.0`. Es wurden keine privaten `.rm`-Dateien vom Gerät kopiert oder verarbeitet.

## Implementierter Proof of Concept

`paper-pro-app/rm_parser.py` enthält zwei bewusst getrennte Verträge:

1. `inspect_rm_header(data)` erkennt ein öffentlich beschriebenes v6-Headerpräfix. Der v6-Payload wird nicht dekodiert; das Ergebnis lautet ausdrücklich `v6_payload_not_implemented`. v5 und unbekannte/truncated Daten führen zu klaren Fehlerstatus.
2. `parse_synthetic_fixture(data)` liest ausschließlich das repository-eigene JSON-Format `remarkable-stroke-fixture-v1` und erzeugt ein strukturiertes Stroke-Modell.

`render_svg(document)` rendert dieses synthetische Stroke-Modell ohne Drittanbieterabhängigkeit in SVG. Die Fixture liegt unter `paper-pro-app/tests/fixtures/synthetic_strokes.json` und enthält keine private Notiz.

## Unterstützungsgrenze

| Funktion | Status |
|---|---|
| Öffentliche v6-Headerkennung | implementiert |
| v6-Block-/CRDT-Payload dekodieren | offen; bewusst nicht vorgetäuscht |
| v3/v4/v5 dekodieren | nicht unterstützt |
| Synthetisches Stroke-Modell | implementiert |
| Stroke-Modell → SVG | implementiert |
| `.rm`-Datei vom Gerät lesen | nicht durch diesen Parser aktiviert |
| PNG mit Paper-Pro-Template rendern | offen |
| Textboxen, CRDT-Löschungen, Ebenen, Farben vollständig abbilden | offen |

## Lizenz- und Abhängigkeitsentscheidung

Der Proof of Concept verwendet ausschließlich Python-Standardbibliothek und eigenes Testformat. Es wird kein Community-Code vendored und keine Drittanbieter-Abhängigkeit in die Geräte-App eingebaut. Die genannten MIT-Projekte sind Referenzen; bei einer späteren Übernahme müssten Copyright-/Lizenzhinweise und eventuelle gebündelte Schriftlizenzen separat geprüft werden. Der aktuelle SVG-Renderer verwendet keine fremden Fonts.

## Datenschutz und Gerätesicherheit

Der Parser wird nicht von `DevicePageSource` aufgerufen. Der Device-Adapter liefert weiterhin nur den neuesten `.rm`-Kandidaten als Metadaten; er öffnet keine Datei und überträgt keinen Rohinhalt. Es gibt keinen OpenAI-Aufruf, keinen HTTP-Client in der App, keinen Xochitl-Stopp und keine Schreiboperation.

## Nächster sicherer Schritt

Als nächstes kann ein isolierter Test mit einer öffentlich bereitgestellten, MIT-lizenzierten `.rm`-Fixture erfolgen. Erst wenn Header, Blockgrenzen und Stroke-Punkte reproduzierbar validiert sind, darf ein Parser in den Device-Adapter integriert werden. Private Gerätedateien bleiben bis zu einer gesonderten Freigabe und einem gesicherten, lokalen Test außerhalb des Projekts.

