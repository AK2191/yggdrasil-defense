# Designkonzept: KI-Notizbuch auf dem reMarkable Paper Pro

**Status:** erster visueller und technischer Designstand  
**Stand:** 11. Dezember 2026  
**Geltungsbereich:** Konzept und Proof-of-Concept-Vorbereitung; keine Geräteänderung

Dieses Dokument konkretisiert das Zielbild aus [`reMarkable-Paper-Pro-KI-Notizbuch-Konzept.md`](reMarkable-Paper-Pro-KI-Notizbuch-Konzept.md). Es beschreibt eine empfohlene Darstellung, zwei Alternativen und den sicheren Datenfluss. Ob eine native reMarkable-Seite direkt bearbeitet werden kann, ist noch nicht bestätigt und muss technisch geprüft werden.

## 1. Nutzerabsicht und Designprinzipien

Der Nutzer schreibt eine Frage oder Aufgabe handschriftlich auf dem Paper Pro, löst die KI-Verarbeitung bewusst aus und erhält eine klar erkennbare Antwort im selben Notizkontext. Die ursprüngliche Handschrift bleibt jederzeit erhalten.

Für die erste Gestaltung gelten diese Prinzipien:

- Originalinhalt und KI-Inhalt müssen visuell eindeutig unterscheidbar sein.
- Der natürliche Schreibfluss geht von oben nach unten; deshalb ist „Antwort darunter“ die bevorzugte Darstellung.
- Die Seite darf nicht bis an den Rand gefüllt werden. Lesbarkeit und ein sicherer Rand sind wichtiger als maximale Textmenge.
- Jede Antwort erhält einen sichtbaren KI-Kopf, zum Beispiel `KI-ANTWORT` mit Datum/Uhrzeit oder einer kurzen Referenz.
- Der Nutzer sieht vor dem Senden, welche Seite oder welcher markierte Bereich verarbeitet wird.
- Eine technische Unsicherheit darf nicht zu einer stillen Änderung der Originalseite führen.

## 2. Layoutvarianten

### Variante A — Original oben, Antwort darunter

```text
┌──────────────────────────────────────────────┐
│ Seite 12                         [Notiz]      │
│                                              │
│  [handschriftliche Frage / Skizze]           │
│  „Wie bereite ich mich auf ... vor?“         │
│                                              │
│  ───── Sicherheitsabstand ─────              │
│  KI-ANTWORT · 11.12.2026                     │
│  Eine kurze direkte Antwort ...              │
│  • nächster Schritt                          │
│  • wichtige Einschränkung                    │
│                                              │
│  [Fortsetzung auf Seite 13, falls nötig]     │
└──────────────────────────────────────────────┘
```

**Vorteile:** entspricht dem gewohnten Schreibfluss, funktioniert auch bei schmalen Seitenbreiten und lässt die räumliche Beziehung zwischen Frage und Antwort verständlich.  
**Risiken:** Bei einer Notiz nahe am unteren Rand reicht die Restfläche oft nicht für die Antwort. Dann muss frühzeitig eine Fortsetzungsseite verwendet werden.

### Variante B — Original links, Antwort rechts

```text
┌──────────────────────────────────────────────┐
│ Seite 12                         [Notiz]      │
│                                              │
│  ORIGINAL              │  KI-ANTWORT         │
│  [Handschrift]         │  direkte Antwort    │
│  [Handschrift]         │  • Punkt 1          │
│  [Skizze]              │  • Punkt 2          │
│                        │                     │
│                        │  [Fortsetzung ...]  │
└──────────────────────────────────────────────┘
```

**Vorteile:** Frage und Antwort sind auf einen Blick vergleichbar; die Originalhandschrift kann in einem eigenen Bereich geschützt werden.  
**Risiken:** Die nutzbare Breite halbiert sich ungefähr. Das ist für handschriftliche Skizzen und E-Inink-Text problematisch, erfordert mehr Umbrüche und kann auf kleinen oder bereits vollen Seiten unruhig wirken. Die Variante bleibt deshalb eine optionale, technisch zu prüfende Ansicht.

### Variante C — Originalseite unverändert plus Antwort-Fortsetzungsseite

```text
Originalseite 12 (unverändert)       Antwortseite 13
┌──────────────────────────────┐    ┌──────────────────────────────┐
│ handschriftliche Originalnotiz│    │ ANTWORT ZU SEITE 12          │
│ bleibt vollständig erhalten   │ -> │ KI-ANTWORT                   │
│                              │    │ [Antwort mit Umbruch]         │
└──────────────────────────────┘    │ [optional weitere Seite]      │
                                    └──────────────────────────────┘
```

**Vorteile:** schützt die Originalseite am zuverlässigsten und ist der belastbare Fallback, falls natives Anhängen oder die Platzberechnung nicht sicher möglich ist. Auch lange Antworten bleiben lesbar.  
**Risiken:** Die Antwort befindet sich auf einer neuen Seite; die Navigation und der sichtbare Verweis auf die Ursprungsseite müssen zuverlässig funktionieren.

## 3. Empfehlung für die erste Version

**Primäre Nutzeransicht: Variante A.** Sie passt am besten zum vertikalen Schreibfluss, nutzt die Seite effizient und ist auf E-Ink mit kurzen Absätzen gut lesbar.

**Verlässlicher Fallback: Variante C.** Wenn die Restfläche nicht ausreicht oder der Proof of Concept keinen sicheren direkten Eingriff in eine native Seite ermöglicht, wird eine neue Antwortseite erzeugt. Die Originalseite wird dabei nicht verändert.

**Variante B zunächst nicht als Standard.** Sie kann später für kurze, klar abgegrenzte Fragen getestet werden, ist aber wegen der begrenzten Spaltenbreite und des höheren Umbruchrisikos nicht die erste Empfehlung.

Diese Empfehlung ist eine Designannahme für den ersten Prototyp. Die endgültige Präferenz des Nutzers und die technische Machbarkeit des nativen Anhängens bleiben offene Entscheidungen.

## 4. Positionierung, Abstand und Umbruch

Die Werte werden im Renderer als konfigurierbare, relative Maße geführt. Sie dürfen nicht als bestätigte Paper-Pro-Hardwaregrenzen verstanden werden.

1. **Sicherheitsrand:** Original- und Antwortbereich bleiben innerhalb eines konfigurierten Randes. Kein automatisch eingefügter Inhalt wird über bestehende Striche oder außerhalb der Seite gezeichnet.
2. **Ermittlung des Originalbereichs:** Der Renderer verwendet die niedrigste relevante Position der ausgewählten Handschrift plus einen festen vertikalen Abstand. Leere Randbereiche werden nicht als Inhalt gewertet.
3. **Antwortkopf:** Vor dem Antworttext steht immer eine klar erkennbare Kennzeichnung wie `KI-ANTWORT` und eine Referenz zur Ursprungsseite.
4. **Mindestfläche:** Reicht die verbleibende Fläche nicht für Antwortkopf plus mindestens zwei lesbare Textzeilen, beginnt die Antwort auf einer Fortsetzungsseite.
5. **Umbruch:** Umbruch erfolgt an Wortgrenzen; einzelne Wörter werden nur als letzter Ausweg geteilt. Überschriften und Aufzählungspunkte bleiben möglichst zusammen.
6. **Platzmangel:** Passt nur ein sinnvoller Teil auf die aktuelle Seite, darf dieser Teil unterhalb der Notiz stehen. Der restliche Text wird auf einer Fortsetzungsseite mit `FORTSETZUNG DER KI-ANTWORT ZU SEITE <n>` fortgeführt.
7. **Überfüllungsschutz:** Der Renderer bricht ab und zeigt einen verständlichen Fehler, wenn die Eingabe bereits den verfügbaren Bereich überdeckt oder keine sichere Position bestimmt werden kann. Er überschreibt nicht automatisch vorhandene Inhalte.
8. **Wiederholung:** Jede Verarbeitung erhält eine Seitenreferenz und eine Anfrage-ID. Eine erneute Verarbeitung erzeugt zunächst eine prüfbare neue Antwort; Duplikate werden nicht still in die Originalseite geschrieben.

## 5. Sichtbare Zustände auf dem Gerät

| Zustand | Sichtbare Rückmeldung | Erlaubte Aktionen |
|---|---|---|
| Bereit | `KI-Antwort erzeugen` und ausgewählte Seite/Bereich | Auswahl ändern, Verarbeitung starten |
| Auswahl | Markierung und Zusammenfassung „Seite 12 wird verarbeitet“ | bestätigen, abbrechen |
| Wird verarbeitet | Fortschritt wie „Seite wird sicher übertragen …“ | abbrechen, sofern technisch möglich |
| Antwort verfügbar | Vorschau mit `KI-ANTWORT`, Unsicherheiten und Layoutziel | einfügen, verwerfen, erneut erzeugen |
| Teilweise eingefügt | Hinweis auf Antwortseite und Ursprungsseite | Antwortseite öffnen, weiterarbeiten |
| Fehler | verständliche Ursache, zum Beispiel Netzwerkfehler | erneut versuchen, Auswahl ändern, abbrechen |

Die Statusanzeige darf keine API-Schlüssel, vollständigen Debug-Logs oder unnötigen privaten Notiztext offenlegen.

## 6. End-to-End-Datenfluss

```text
Stiftstrich auf Paper Pro
        │
        ▼
Paper-Pro-App: Seite/Bereich auswählen, Vorschau und Nutzerfreigabe
        │  verschlüsselte Verbindung (TLS)
        ▼
Backend: Geräteauthentifizierung, Größen-/Formatprüfung, Anfrage-ID
        │  API-Schlüssel bleibt ausschließlich hier
        ▼
OpenAI-API: Handschrift/Bild verstehen und strukturiertes Ergebnis erzeugen
        │
        ▼
Backend: Schema validieren, Unsicherheiten prüfen, Antwort zurückgeben
        │
        ▼
Paper-Pro-App / Renderer: Position, Umbruch und Platzbedarf berechnen
        │
        ├── sicher möglich: Antwort als Vorschau unterhalb einfügen (Variante A)
        └── nicht sicher/möglich: Antwort-Fortsetzungsseite erzeugen (Variante C)
```

Die direkte Bearbeitung einer bestehenden nativen reMarkable-Seite ist in diesem Ablauf nur ein zu verifizierender Proof of Concept. Der Fallback darf nicht davon abhängen.

## 7. Beispiel einer sicheren API-Schnittstelle

Die folgende Schnittstelle ist ein konzeptionelles Beispiel. Sie enthält keinen echten Schlüssel und schreibt keinen Schlüssel auf das Gerät.

### Anfrage: Paper-Pro-App an Backend

```http
POST https://backend.example.invalid/v1/notebook/answers
Authorization: Bearer <device-session-token>
Content-Type: application/json
Idempotency-Key: <request-id>
```

```json
{
  "notebook_id": "notebook-reference",
  "page_id": "page-12",
  "selection": "full_page",
  "image": {
    "content_type": "image/png",
    "base64": "<page-image-payload>"
  },
  "mode": "answer",
  "language_hint": "de",
  "layout": {
    "preferred": "append_below",
    "continuation_allowed": true
  },
  "retention": "request_only"
}
```

### Antwort: Backend an Paper-Pro-App

```json
{
  "request_id": "request-reference",
  "language": "de",
  "title": "Vorbereitung",
  "answer_markdown": "Bereite dich mit einer kurzen Checkliste vor ...",
  "confidence": "high",
  "uncertainties": [],
  "needs_follow_up": false,
  "follow_up_question": null,
  "layout_hint": "append_below",
  "continuation_allowed": true
}
```

Sicherheitsregeln für diese Schnittstelle:

- Die App erhält nur ein kurzlebiges Geräte-/Sitzungstoken; der OpenAI-API-Schlüssel liegt ausschließlich als geschütztes Backend-Geheimnis.
- Das Backend akzeptiert nur TLS-Verbindungen, validiert Authentifizierung, Dateityp, Größe und Schema und protokolliert keine vollständigen Notizinhalte.
- `request_only` bedeutet: Bild und Antwort werden nach der Verarbeitung gelöscht, sofern keine ausdrücklich bestätigte Fehleranalyse erforderlich ist.
- Die Anfrage-ID verhindert unkontrollierte Wiederholungen und unterstützt eine nachvollziehbare Antwortzuordnung.
- Für den Proof of Concept werden ausschließlich künstliche oder freigegebene Testnotizen verwendet.

## 8. Beispielseite

```text
┌──────────────────────────────────────────────┐
│ Seite 12                                      │
│                                              │
│  HANDSCHRIFTLICHE NOTIZ                      │
│  „Was sollte ich vor dem Kundentermin         │
│   morgen vorbereiten?“                        │
│                                              │
│  ───────────── Abstand ─────────────          │
│  KI-ANTWORT                                   │
│  Vorbereitung für den Kundentermin:           │
│  • Ziel und gewünschtes Ergebnis notieren.   │
│  • Die wichtigsten Fragen vorbereiten.       │
│  • Relevante Unterlagen bereitlegen.         │
│                                              │
│  Antwort zu Seite 12 · aus KI-Verarbeitung   │
└──────────────────────────────────────────────┘
```

Bei zu wenig Restfläche bleibt die handschriftliche Notiz unverändert und die Antwort beginnt stattdessen auf:

```text
┌──────────────────────────────────────────────┐
│ FORTSETZUNG DER KI-ANTWORT ZU SEITE 12       │
│                                              │
│  Vorbereitung für den Kundentermin:           │
│  • Ziel und gewünschtes Ergebnis notieren.   │
│  • Die wichtigsten Fragen vorbereiten.       │
└──────────────────────────────────────────────┘
```

## 9. Review-, Test- und Freigabegrenzen

Vor einer Geräteintegration müssen mindestens diese Punkte mit Testdaten geprüft werden:

- Erfolgsfall: lesbare deutsche Frage, Variante A, Antwort unterhalb der Notiz.
- Platzmangel: Antwort wird sicher auf Variante C fortgesetzt.
- Fehlerfall: Netzwerk- oder API-Ausfall zeigt eine verständliche Meldung; die Originalseite bleibt unverändert.
- Abbruch/Verwerfen: keine Antwort wird eingefügt, die Originalhandschrift bleibt unverändert.
- Wiederholung: gleiche Seite erzeugt keine unkontrollierte Duplikatänderung.
- Datenschutz: übertragen werden nur freigegebene Testdaten; Logs enthalten keinen vollständigen privaten Seiteninhalt.
- Sicherheit: kein API-Schlüssel in App, Dokumenten, Testdaten oder Repository.
- Kompatibilität: direkter Zugriff auf eine native Seite wird nur nach einem separaten Proof of Concept als unterstützt betrachtet.

**Nächste Nutzerentscheidung:** Soll Variante A als sichtbares Zielbild für den ersten Layout-Prototyp bestätigt werden, mit Variante C als verbindlichem Fallback? Variante B kann danach separat als optionaler Kurzantwort-Modus bewertet werden.

## 10. Visuelle Prüfung

Der klickbare lokale Mock unter [`prototype/index.html`](prototype/index.html) macht die fünf Prozesszustände und die drei Layoutvarianten direkt im Browser nachvollziehbar. Er ist bewusst ohne externe Abhängigkeiten und ohne echte API-/Geräteintegration umgesetzt.

Die native nächste Stufe ist in [`paper-pro-app/`](paper-pro-app/) vorbereitet. Das Backend mit Mock-Standard und optionalem, umgebungsvariablenbasiertem OpenAI-Adapter liegt in [`backend/`](backend/). Beide Stufen behalten die direkte native Seitenerweiterung als ungeprüften Proof of Concept und verwenden die Fortsetzungsseite als sicheren Fallback.
