# Phase 3: `.rm` v6 Decoder und Stroke-Renderer

## Review und belastbare Quelle

Die offizielle reMarkable-Dokumentation beschreibt Xochitl und den Speicherort
der Dokumente, veröffentlicht aber keine vollständige `.rm`-Binärspezifikation.
Xochitl ist proprietär und versionsabhängig. Der Decoder ist deshalb kein
versprochenes natives Geräte-Interface, sondern ein isolierter Parser für Bytes,
die der Aufrufer ausdrücklich bereitstellt.

Als öffentliche Testgrundlage dienen mehrere Dateien aus dem MIT-lizenzierten
Projekt [`ricklupton/rmc`](https://github.com/ricklupton/rmc). Die zugehörige
MIT-Lizenz steht im [Upstream-LICENSE-File](https://github.com/ricklupton/rmc/blob/main/LICENSE).
Die folgenden öffentlichen Fixtures wurden als Base64-Testressourcen übernommen;
die SHA-Werte sind die jeweiligen Upstream-BLOB-SHAs:

| Fixture | Größe | Abdeckung | Upstream-SHA |
|---|---:|---|---|
| [`public_dot.stroke.rm.b64`](../paper-pro-app/tests/fixtures/public_dot.stroke.rm.b64) | 606 B | ein v6-Line-Block, Punktversion 1 | `8a36ee640ac08c94824b29b0ac80855ba8906152` |
| [`public_layers.rm.b64`](../paper-pro-app/tests/fixtures/public_layers.rm.b64) | 1.196 B | zwei Strokes, Layer-Blöcke | `ef5a02aff744113984a95a4a8a6351a4534dd262` |
| [`public_text_multiple_lines.rm.b64`](../paper-pro-app/tests/fixtures/public_text_multiple_lines.rm.b64) | 419 B | Textblöcke ohne Ink-Rendering | `1fad2cb4a57f4d99af00fe8503cc404fddef5ccd` |
| [`public_lines_v2.rm.b64`](../paper-pro-app/tests/fixtures/public_lines_v2.rm.b64) | 7.475 B | zehn Strokes, Line-Punktversion 2 | `25ac522407838447a62c797557768912a0b50c64` |

Das sind öffentliche Testdateien, keine Kopien privater Paper-Pro-Notizen.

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

## Explizite lokale Testseiten-Vorschau

Der native `DevicePageSource` bleibt absichtlich metadata-only: Er scannt nur
Kandidaten und öffnet keine `.rm`-Datei. Für eine ausdrücklich freigegebene
lokale Testseite gibt es deshalb die separate Tool-Funktion
[`render_rm_preview.py`](../paper-pro-app/tools/render_rm_preview.py).

Sie liest genau einen vom Nutzer angegebenen `.rm`-Pfad über `--input` oder die
Umgebungsvariable `KI_NOTEBOOK_TEST_PAGE` und schreibt nur die mit `--output`
angegebene lokale SVG-Datei. Ohne eine dieser expliziten Angaben passiert kein
Zugriff; der native Mock bleibt unverändert Standard. Das Tool verwendet keinen
HTTP-Client, keinen OpenAI-Aufruf und keinen Xochitl-Zugriff.

Beispiel für einen lokalen Testlauf:

```powershell
$env:KI_NOTEBOOK_TEST_PAGE = 'C:\Pfad\zur\freigegebenen-seite.rm'
python -B paper-pro-app/tools/render_rm_preview.py `
  --output 'C:\Pfad\zur\lokalen-vorschau.svg'
Remove-Item Env:KI_NOTEBOOK_TEST_PAGE
```

Private `.rm`-Dateien und daraus erzeugte SVGs dürfen nicht in Repository,
GitHub-Actions-Artefakte, Commits oder Test-Fixtures gelangen.

Die anschließende lokale Mock-Verarbeitung des dekodierten Modells ist in
[`LOCAL-BACKEND-CHAIN.md`](LOCAL-BACKEND-CHAIN.md) beschrieben. Sie bleibt vom
nativen `DevicePageSource` und vom OpenAI-Datenfluss getrennt.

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

Eine strukturell gültige v6-Datei ohne dekodierbare Line-Blöcke erhält den
Status `rm_v6_structure_ok_no_lines`; daraus wird kein leerer handschriftlicher
Inhalt abgeleitet.

## Tests und Datenschutz

`paper-pro-app/tests/test_rm_parser.py` prüft:

- vier öffentliche MIT-v6-Fixtures einschließlich Layer-, Text- und
  Punktversion-2-Abdeckung;
- SVG-Ausgabe nur für zuverlässig dekodierte Ink-Strokes;
- Line-Punktversion 2 zusätzlich mit synthetischem v6-Block;
- synthetische Mehrfach-Strokes im bestehenden JSON-Vertrag;
- leere v6-Seite, beschädigten Payload und alte v5-Kopfzeile;
- ungültige synthetische Fixtures und das Fehlen von Drittanbieterimports.

Es gibt keinen Live-OpenAI-Aufruf, keinen HTTP-Client im Parser, keinen Zugriff
auf Xochitl und keine Geräteänderung. Private `.rm`-Dateien werden weder in das
Repository kopiert noch in Tests verwendet.

## Nächster sicherer Schritt

Die öffentliche Fixture-Abdeckung reicht für einen isolierten read-only
Smoke-Test der Seitenerkennung aus, aber noch nicht für die automatische
Inhaltsverarbeitung der App. Der nächste sichere Gerätetest ist ausschließlich
eine Metadatenaufnahme durch den Nutzer, zum Beispiel:

```sh
find /home/root/.local/share/remarkable/xochitl -type f -name '*.rm' \
  -printf '%T@ %s %p\n' | sort -nr | head -n 5
```

Dieser Befehl liest nur Pfad, Änderungszeit und Größe. Er kopiert keine Datei,
stoppt Xochitl nicht und übergibt keinen Notizinhalt. Vor einer tatsächlichen
lokalen Parserübergabe muss der konkrete Kandidat separat bestätigt werden.
Das direkte Schreiben oder Überschreiben nativer Seiten bleibt ausgeschlossen.
