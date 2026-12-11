# Phase 3: `.rm` v6 Decoder und Stroke-Renderer

## Review und belastbare Quelle

Die offizielle reMarkable-Dokumentation beschreibt Xochitl und den Speicherort
der Dokumente, veröffentlicht aber keine vollständige `.rm`-Binärspezifikation.
Xochitl ist proprietär und versionsabhängig. Der Decoder ist deshalb kein
versprochenes natives Geräte-Interface, sondern ein isolierter Parser für Bytes,
die der Aufrufer ausdrücklich bereitstellt.

Als öffentliche Testgrundlage wird die Datei
[`dot.stroke.rm`](https://github.com/ricklupton/rmc/blob/main/tests/rm/dot.stroke.rm)
aus dem MIT-lizenzierten Projekt
[`ricklupton/rmc`](https://github.com/ricklupton/rmc) verwendet. Die zugehörige
MIT-Lizenz steht im [Upstream-LICENSE-File](https://github.com/ricklupton/rmc/blob/main/LICENSE).
Die Fixture wurde als Base64-Testressource unter
[`public_dot.stroke.rm.b64`](../paper-pro-app/tests/fixtures/public_dot.stroke.rm.b64)
übernommen; Upstream-BLOB-SHA: `8a36ee640ac08c94824b29b0ac80855ba8906152`.
Das ist eine öffentliche Testdatei, keine Kopie einer privaten Paper-Pro-Notiz.

Weitere öffentliche MIT-Referenzen für die Strukturprüfung sind
[`rmscene`](https://github.com/ricklupton/rmscene),
[`remarkable-rm`](https://github.com/Scratchydisk/remarkable-rm) und
[`go-rmscene`](https://github.com/alexgorbatchev/go-rmscene). Kein fremder
Quellcode wird vendored und keine dieser Quellen wird als reMarkable-
Kompatibilitätsgarantie behandelt.

## Implementierter Umfang

[`paper-pro-app/rm_parser.py`](../paper-pro-app/rm_parser.py) verwendet nur die
Python-Standardbibliothek und unterstützt den folgenden nachvollziehbaren
Subset:

- exakte 43-Byte-v6-Kopfzeile `reMarkable .lines file, version=6`;
- begrenzte Top-Level-Blocklängen und Little-Endian-/varuint-/CRDT-ID-Lesen;
- `SceneLineItemBlock` (Blocktyp `0x05`) mit Line-Payload-Version 1 und 2;
- Stroke-Punkte mit Koordinaten und normalisiertem Druckwert;
- bekannte öffentliche `PenColor`-IDs sowie ein optionales RGBA-Feld;
- dependency-freies Stroke-Modell und SVG-Renderer;
- unbekannte Top-Level-Blöcke werden übersprungen und als
  `unsupported_features` zurückgegeben, statt stillschweigend als vollständig
  interpretiert zu gelten.

Die Renderer-Fläche `1404 x 1872` ist im aktuellen PoC ein expliziter
Fallback-Viewport und wird nicht aus einer nativen Paper-Pro-Seite behauptet.
`DevicePageSource` ruft den Parser weiterhin nicht auf und liest weiterhin keine
Gerätedatei.

## Bewusst nicht als unterstützt ausgegeben

| Funktion | Status |
|---|---|
| v6-Header | implementiert |
| Line-Blocks und Punktversion 1/2 | implementiert |
| Stroke → SVG | implementiert |
| unbekannte Top-Level-Blöcke | sicher übersprungen und markiert |
| CRDT-Löschungen/Tombstones | nicht angewendet; nur als nicht unterstützt markiert |
| Ebenen-/Scene-Tree-Semantik | nicht rekonstruiert; nicht unterstützt |
| Textboxen/Glyphen/Textformatierung | nicht dekodiert |
| Templates/Papierhintergründe | nicht dekodiert |
| vollständige Farb-/Werkzeugsemantik | nicht vollständig; bekannte IDs nur als Rendererfarbe |
| v3/v4/v5 | nicht unterstützt |
| aktuelle, ausgewählte Xochitl-Seite | nicht garantiert; Scanner-Heuristik bleibt getrennt |
| Schreiben in native Seiten | nicht implementiert |

Insbesondere bedeutet ein erfolgreiches `rm_v6_lines_ok` nur: Die unterstützten
Line-Blöcke konnten sicher gelesen werden. Nicht unterstützte CRDT-, Text- oder
Layer-Informationen bleiben in `unsupported_features` sichtbar und dürfen noch
nicht an den Backend-/OpenAI-Datenfluss übergeben werden.

## Tests und Datenschutz

`paper-pro-app/tests/test_rm_parser.py` prüft:

- die echte öffentliche MIT-v6-Fixture und SVG-Ausgabe;
- Line-Punktversion 2 mit synthetischem v6-Block;
- synthetische Mehrfach-Strokes im bestehenden JSON-Vertrag;
- leere v6-Seite, beschädigten Payload und alte v5-Kopfzeile;
- ungültige synthetische Fixtures und das Fehlen von Drittanbieterimports.

Es gibt keinen Live-OpenAI-Aufruf, keinen HTTP-Client im Parser, keinen Zugriff
auf Xochitl und keine Geräteänderung. Private `.rm`-Dateien werden weder in das
Repository kopiert noch in Tests verwendet.

## Nächster sicherer Schritt

Vor einer Integration in `DevicePageSource` muss ein isolierter Review mit
weiteren öffentlichen v6-Fixtures klären, wie Löschungen, Layer-Reihenfolge,
Papiergröße und Textobjekte behandelt werden. Erst danach darf ein read-only
Geräteadapter eine ausdrücklich freigegebene lokale Datei an den Parser geben.
Das direkte Schreiben oder Überschreiben nativer Seiten bleibt bis zu einem
separaten Proof of Concept ausgeschlossen.

