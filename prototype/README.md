# Lokaler visueller Prototyp

Dieser Prototyp zeigt den vorgesehenen Bedien- und Layoutablauf für das KI-Notizbuch auf dem reMarkable Paper Pro. Er ist ein lokaler Mock: Es gibt keine Geräteintegration, keinen echten OpenAI-Aufruf und keine Netzwerkanfrage.

## Start

`index.html` direkt im Browser öffnen. Es ist kein Server, kein Build-System und keine Installation erforderlich.

## Enthaltene Ansichten

- **1. Schreiben:** Originalhandschrift ohne Antwort.
- **2. Auslösen:** Seite 12 ist ausgewählt und wartet auf die Freigabe.
- **3. Verarbeitung:** lokaler Ladezustand mit dem Datenfluss App → Backend → OpenAI-API.
- **4. Antwort darunter:** empfohlene Darstellung mit `KI-ANTWORT` unterhalb der Notiz.
- **5. Kein Platz:** Originalseite bleibt unverändert; die Antwort erscheint auf einer Fortsetzungsseite 13.

Über die rechte Steuerung können die Prozessschritte und die Layoutvarianten **Darunter**, **Rechts daneben** und **Fortsetzungsseite** direkt geöffnet werden. „Antwort erzeugen“ simuliert die Verarbeitung mit einer kurzen Verzögerung. „Zurücksetzen“ stellt den Ausgangszustand wieder her.

## Sicherheits- und Mock-Grenzen

- `app.js` enthält keine `fetch`- oder XHR-Anfrage und keine externe URL.
- Es gibt keine API-Schlüssel, Tokens oder privaten Notizinhalte.
- Backend und OpenAI-API sind nur als beschriftete Mock-Schichten im Workflow dargestellt.
- Die direkte Änderung einer nativen reMarkable-Seite ist nicht implementiert. Die Fortsetzungsseite ist der sichere visuelle Fallback.

## Nächster technischer Schritt

Nach Bestätigung des Layouts folgt ein isolierter API-Mock-Test mit künstlichen Seitendaten. Erst danach werden Paper-Pro-SDK, OS-Version, Seitenerfassung und die sichere Backend-Authentifizierung als separate Proofs of Concept geprüft.
