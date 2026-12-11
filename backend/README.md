# Backend-Prototyp

Der Dienst nimmt eine freigegebene Seitendarstellung entgegen und gibt das vereinbarte Antwortschema zurück. Standardmäßig ist der Dienst im Mock-Modus und verarbeitet die Anfrage nur lokal.

## Start im sicheren lokalen Mock-Modus

```powershell
python backend/server.py
```

Standard: `127.0.0.1:8787`, `KI_NOTEBOOK_MODE=mock`. Der Dienst speichert keine Seitendaten und schreibt keine Request-Inhalte ins Log.

Eine Bindung außerhalb von Loopback wird ohne `BACKEND_DEVICE_TOKEN` abgelehnt. Zusätzlich muss dafür `BACKEND_TLS_TERMINATED=1` gesetzt sein; diese Variable aktiviert kein TLS, sondern bestätigt nur, dass ein vertrauenswürdiger TLS-Reverse-Proxy davorsteht. Unverschlüsseltes HTTP direkt über WLAN ist nicht freigegeben.

## Schnittstelle

- `GET /health`
- `POST /v1/notebook/answers`

Die POST-Anfrage enthält `page_id`, ein `image`-Objekt mit `image/png` und Base64 sowie `layout.preferred`. Die Antwort enthält mindestens `title`, `answer_markdown`, `confidence`, `uncertainties`, `layout_hint` und `continuation_allowed`.

Für den lokalen `.rm`-Proof of Concept existiert zusätzlich der getrennte
Vertrag `source: "rm_v6_strokes"`. Er nimmt nur Parser-Metadaten wie
`block_count`, `line_count` und `point_count` entgegen, nie Rohpunkte und nicht
als Bild getarnte SVG-Daten. `process_stroke_model()` ist ausdrücklich
mock-only, liefert `mode: "mock"` und behauptet keine OCR- oder
Inhaltserkennung. Der opt-in CLI-Einstieg ist in
[`docs/LOCAL-BACKEND-CHAIN.md`](../docs/LOCAL-BACKEND-CHAIN.md) beschrieben.

Wenn `BACKEND_DEVICE_TOKEN` gesetzt ist, muss der Client zusätzlich `Authorization: Bearer <token>` senden. Jede Anfrage wird über `Idempotency-Key` oder `request_id` im Prozessspeicher dedupliziert; Bilddaten werden nicht im Cache gespeichert. Für eine echte Bereitstellung sind TLS-Reverse-Proxy, Geräte-/Session-Token, Rate-Limits und ein verteilter Idempotenzspeicher noch separat zu härten.

## Optionaler OpenAI-Adapter

Der Adapter wird nur aktiviert, wenn beide Bedingungen erfüllt sind:

```powershell
$env:KI_NOTEBOOK_MODE = 'openai'
$env:OPENAI_API_KEY = '<nur in der Backend-Umgebung setzen>'
python backend/server.py
```

Der Schlüssel wird ausschließlich aus der Prozessumgebung gelesen. Er steht nicht in der App, im Repository oder in Testdateien. Ohne `OPENAI_API_KEY` beendet der Adapter die Anfrage mit einem verständlichen Konfigurationsfehler. Tests setzen absichtlich keinen Schlüssel und rufen den Provider nicht auf.

## Test

```powershell
python -m unittest discover -s backend -p 'test_*.py'
```

Die Tests prüfen die Request-Verarbeitungsgrenze socketfrei. Ein Live-HTTP-Smoke-Test wurde in der verwalteten Arbeitsumgebung nicht ausgeführt, weil lokale Socket-Bindings dort mit `WinError 10013` gesperrt sind.

