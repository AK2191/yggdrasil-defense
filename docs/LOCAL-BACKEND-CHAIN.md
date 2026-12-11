# Lokale Backend-Kette für den `.rm`-Proof of Concept

## Review-Entscheidung

Der v6-Parser liefert ein dekodiertes Stroke-Modell, aber kein erkanntes
Handschrift- oder Textverständnis. Deshalb verwendet die lokale Kette einen
separaten Vertrag `source: "rm_v6_strokes"`. Ein Stroke-Modell wird nicht als
`image/png` ausgegeben und nicht in den späteren OpenAI-Bildpfad eingeschleust.

Der Standard ist offline und Mock-only. Die Kette liest nur eine ausdrücklich
angegebene lokale `.rm`-Datei. Sie scannt Xochitl nicht, öffnet keinen Socket,
stoppt keinen Prozess und ändert keine Paper-Pro-Seite.

## Datenfluss

```text
explizite .rm-Datei
  -> rm_parser.parse_rm_v6()
  -> Metadaten des Stroke-Modells (keine Rohpunkte im Request)
  -> backend.validate_stroke_request()
  -> backend.process_stroke_model() [deterministischer Mock]
  -> validiertes Antwortschema + lokales JSON/SVG
```

Die Antwort nutzt das zentrale Schema aus dem Konzeptdokument und ist durch
`mode: "mock"` gekennzeichnet. `answer_markdown` sagt ausdrücklich, dass keine
OCR- oder Inhaltsaussage erzeugt wurde. Auch bei einer leeren Seite wird keine
Bedeutung erfunden.

## Lokale Verwendung

Nur mit einer ausdrücklich freigegebenen lokalen Testdatei und absoluten
Ausgabepfaden:

```powershell
python -B paper-pro-app/tools/local_backend_chain.py `
  --input 'C:\Pfad\zur\freigegebenen-seite.rm' `
  --output 'C:\Temp\remarkable-chain.json' `
  --svg-output 'C:\Temp\remarkable-chain.svg'
```

Alternativ kann `KI_NOTEBOOK_TEST_PAGE` den Input liefern. Ohne `--input` und
ohne diese Umgebungsvariable bleibt der Pfad inaktiv. Die Ausgabedatei enthält
nur Status, Zähler und die validierte Mock-Antwort; der Eingabepfad und die
Stroke-Rohdaten werden nicht geschrieben.

Layouts `append_below`, `side` und `continuation` werden unverändert durch den
Mock-Vertrag geführt. Fehlerfälle können lokal reproduziert werden:

```powershell
python -B paper-pro-app/tools/local_backend_chain.py --output C:\Temp\result.json --simulate-timeout
python -B paper-pro-app/tools/local_backend_chain.py --output C:\Temp\result.json --simulate-abort
```

Die Simulationen benötigen trotzdem einen gültigen expliziten Input und rufen
das Backend nicht auf. Bestehende Ausgaben werden nur mit `--force` ersetzt.

## Datenschutz und Grenze

Für die [native Qt-Vorschau](../paper-pro-app/README.md) erzeugt der Build mit
demselben Adapter Demo-JSON aus zwei öffentlichen MIT-Fixtures. Qt liest das
eingebettete JSON und zeigt Titel und Antworttext mit Mock-Kennzeichnung im
gewählten Vorschau-Layout an. `no_supported_lines` zeigt einen eigenen Leerzustand.
Die Testaktionen prüfen Zeitüberschreitung und Leerfall. Abbrechen invalidiert
die laufende Vorschauanfrage im Controller. Python und das lokale Ergebnis auf
Datenträger werden nur für den Build mit öffentlichen Eingaben benötigt.

- `backend/server.py` akzeptiert den neuen Vertrag nur als lokalen Stroke-v6-
  Mock; der native Client erhält weiterhin keinen HTTP-Client.
- `OPENAI_API_KEY` wird von dieser Kette nicht gelesen und es gibt keinen
  externen Aufruf. Der bestehende OpenAI-Adapter bleibt ein getrenntes,
  ausdrücklich zu aktivierendes Backend-Thema.
- Private Testseiten und daraus erzeugte JSON-/SVG-Dateien gehören nicht in
  Repository, GitHub-Commits, CI-Artefakte oder Logs.
- Ein echter Cloud-Schritt müsste später ein Bild oder ein anderes belastbar
  unterstütztes Eingabeformat über das TLS-geschützte Backend senden und vorab
  Datenschutz, Authentifizierung und Nutzerfreigabe prüfen.
