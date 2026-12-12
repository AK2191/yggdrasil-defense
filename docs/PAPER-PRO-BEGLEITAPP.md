# KI-Notizbuch-Begleitapp auf dem Paper Pro

Zielgerät ist Paper Pro Ferrari mit Software 3.29.1.0 und SDK/OS 6.0.112.
Der Launcher ist ein manueller USB-Einstieg in eine eigenständige Qt-Quick-App.

| Einstieg | Stand | Grenze |
|---|---|---|
| Schaltfläche in Xochitl | Offen | In der offiziellen Dokumentation findet sich keine öffentliche Plugin- oder Seitenauswahl-API. Xochitl ist proprietär und versionsabhängig. |
| Overlay parallel zu Xochitl | Offen | Die dokumentierte E-Ink-Startfolge pausiert Xochitl. Eine gemeinsame Display-/Touch-Nutzung ist hier unbelegt. |
| Separater USB-Launcher | Implementiert | Ein Aufruf startet die Begleitapp. „Zurück zu Xochitl“ beendet die App und übergibt an den Launcher, der Xochitl wieder startet. |

Quellen: [Xochitl](https://developer.remarkable.com/documentation/xochitl),
[Qt Quick auf dem Paper Pro](https://developer.remarkable.com/documentation/qt_epaper#running-the-application).

## Seitenauswahl und Datenschutz

Die Begleitapp startet in der Offline-Demo. „.rm-Metadaten prüfen“ sucht nach
Änderungszeit und zeigt Größe und Zeit des jüngsten Kandidaten. Der Scanner
öffnet keine `.rm`-Datei und gibt Dateinamen oder Pfade nicht an die UI aus.
Die Kandidatenauswahl belegt nicht, welche Seite in Xochitl geöffnet war.
Der Controller blockiert deshalb die Antworterzeugung aus dieser Quelle.
„Mock-Quelle verwenden“ wechselt zurück zur Beispielnotiz.

Die [lokale Parser-Kette](LOCAL-BACKEND-CHAIN.md) kann eine separat freigegebene
Kopie auf dem PC verarbeiten. Sie bleibt vom Geräte-Scanner getrennt. Für echte
KI-Antworten fehlen die verlässliche Seitenzuordnung mit sichtbarer Bestätigung,
ein geeignetes Eingabeformat und die spätere freigegebene Backend-Anbindung.

## Manueller Gerätetest und Rückkehr

Erst nach separater Freigabe und geprüfter Notizsicherung ausführen. Der
Entwickler-Modus muss bereits aktiv sein. Die Softwareversion am Gerät prüfen,
laufende Notizbearbeitung beenden und das USB-Kabel verbinden.

1. Im erfolgreichen Ferrari-Workflow das Artifact `paper-pro-app-ferrari-<commit>`
   herunterladen. Den ZIP-SHA-256 aus dem Upload-Schritt mit
   `Get-FileHash -Algorithm SHA256 <ZIP>` vergleichen. In einen neuen lokalen
   Ordner entpacken und PowerShell in diesem Ordner öffnen.
2. Beide Programmdateien und die Prüfsummen in einen neuen Geräteordner
   kopieren. Das Passwort ausschließlich am OpenSSH-Prompt selbst eingeben.

   ```powershell
   $device = 'root@10.11.99.1'
   $target = '/home/root/ki-notizbuch-' + [guid]::NewGuid().ToString('N')
   ssh.exe $device "mkdir '$target'"
   if ($LASTEXITCODE -ne 0) { throw 'Geräteordner konnte nicht angelegt werden.' }
   scp.exe .\remarkable_ai_notebook .\start-ki-notizbuch.sh .\SHA256SUMS "${device}:$target/"
   if ($LASTEXITCODE -ne 0) { throw 'Übertragung fehlgeschlagen.' }
   ```

3. Im selben Fenster die Prüfsummen verifizieren und die Begleitapp starten.
   Der Launcher setzt einen laufenden Xochitl-Dienst voraus und startet ihn
   bei regulärem Ende, Programmfehler oder behandelbarem Abbruch erneut.

   ```powershell
   ssh.exe -t $device "cd '$target' && sha256sum -c SHA256SUMS && chmod u+x ./remarkable_ai_notebook && sh ./start-ki-notizbuch.sh"
   ```

4. Mit dem Finger „Antwort erzeugen“ und „Vorschau starten“ tippen.
   In der Seitenleiste alle drei Layouts, Metadatencheck und Mock-Quelle prüfen.
   Bei Bedarf die Seitenleiste hochwischen und unten Leerseite, Fehler,
   Verwerfen und Zurücksetzen ausprobieren. Jede angenommene Aktion erscheint
   oben als „Letzte Eingabe“. Abgeblendete Aktionen sind im aktuellen Zustand
   deaktiviert. Verwende für den ersten Durchlauf den Finger, damit sich
   Touch- und Stiftverhalten getrennt beobachten lassen.
   „Zurück zu Xochitl“ tippen oder im Terminal `Ctrl+C` drücken. Prüfen,
   dass Xochitl aktiv ist und die normale Notizbuchansicht wieder erscheint.

   ```powershell
   ssh.exe $device 'systemctl is-active xochitl'
   ```

Bei Verbindungsabbruch per USB neu verbinden. Wenn die Rückkehr fehlt, diesen
Wiederherstellungsbefehl aus PowerShell ausführen:

```powershell
ssh.exe root@10.11.99.1 'systemctl start xochitl && systemctl is-active xochitl'
```

Bei gewaltsam beendetem Launcher kann die temporäre Sperre bis zum nächsten
Geräteneustart bestehen bleiben. Zuerst Xochitl wiederherstellen und prüfen,
dass die normale Ansicht verfügbar ist. Die Testdateien können beim Rollback
im eigenen Geräteordner verbleiben. Der Launcher wird nur manuell aufgerufen.

Der Startbefehl verwendet weiterhin Qt E-Ink mit automatischer Eingabeerkennung.
Eine Evdev-Gerätenummer oder Kalibrierung ist für diesen Build nicht vorgegeben.
Die Qt-Hosttests prüfen Touch und Maus auf der echten QML-Oberfläche.
Der erneute Test auf dem Paper Pro prüft zusätzlich den gerätespezifischen
Eingabetreiber und die Position der Touch-Ereignisse.

## Stifttest und Diagnose

Die frühere Vorschau hatte Schaltflächen für Touch und Maus, aber keinen
Empfänger für Qt-Tablet-Ereignisse und keine eigene Schreibfläche. Der neue
**Stifttest** nimmt Striche in einer leeren Fläche im Arbeitsspeicher auf.
„Stiftfläche leeren“ verwirft diese Striche. Beim Beenden verfallen sie.
Fingerberührungen auf der Fläche zeichnen keinen Strich.

Für den Gerätetest im selben PowerShell-Fenster nach dem Kopieren direkt in
den Stifttest starten. Das funktioniert auch, wenn der Touch-Einstieg in der
Begleitapp schlecht erreichbar ist:

```powershell
ssh.exe -t $device "cd '$target' && sha256sum -c SHA256SUMS && chmod u+x ./remarkable_ai_notebook && KI_NOTEBOOK_START_PEN_TEST=1 sh ./start-ki-notizbuch.sh"
```

In der weißen Fläche einen Punkt setzen und eine kurze Linie ziehen. Prüfen,
ob „Qt-Stift erkannt“ erscheint, ob der Strichzähler steigt und ob die Linie
unter der Spitze liegt. Anschließend die Fläche leeren und mit **Zurück zu
Xochitl** oder per **Ctrl+C** beenden. Im Terminal muss Xochitl wieder
`active` sein. Falls nötig, den Wiederherstellungsbefehl oben verwenden.

Bleibt die Anzeige bei „Warte auf Qt-Stiftereignis“, die erste Sitzung
beenden und Xochitl wiederherstellen. Der zweite, optionale Test bittet Qt,
sein Evdev-Tablet-Plugin mit automatischer Geräteerkennung zu laden:

```powershell
ssh.exe -t $device "cd '$target' && sha256sum -c SHA256SUMS && chmod u+x ./remarkable_ai_notebook && KI_NOTEBOOK_START_PEN_TEST=1 KI_NOTEBOOK_EVDEV_TABLET=1 sh ./start-ki-notizbuch.sh"
```

Plugin-Verfügbarkeit, Koordinaten und Stiftereignisse auf der Ferrari-Firmware
sind erst am Gerät überprüfbar. Die Begleitapp setzt keine feste
Eingabegerätenummer und verändert die systemweite Eingabekonfiguration nicht.
Für die Rückmeldung reichen die drei Beobachtungen **Qt-Stift erkannt**,
**Strichzähler steigt** und **Linie an der Spitze**. Ein Bild der Notiz ist
dafür überflüssig.

Der Stifttest gehört zur Begleitapp. Die aktive Xochitl-Seite und ihre
Originaldateien bleiben davon getrennt. Das Produktziel erfordert weiterhin
eine bestätigte Quellseite, das Lesen ihres Inhalts, eine Backend-Antwort und
das Erstellen einer neuen Seite oder Version neben dem Original.

[Qt-Tablet-Ereignisse](https://doc.qt.io/qt-6/qtabletevent.html) ·
[Qt-Evdev-Tablet-Plugin](https://doc.qt.io/qt-6/inputs-linux-device.html#pen-based-tablets) ·
[reMarkable Qt-Quick-Anleitung](https://developer.remarkable.com/documentation/qt_epaper)
