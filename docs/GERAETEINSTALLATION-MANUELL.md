# Manuelle Paper-Pro-Installation — noch nicht ausführen

Dieses Dokument ist eine spätere Checkliste, keine Automatisierung. Es darf erst verwendet werden, wenn Backup/Synchronisierung geprüft und der Nutzer die Geräteschritte ausdrücklich freigegeben hat.

## Vorbedingungen

- alle Notizen sind mit der reMarkable-Cloud synchronisiert und zusätzlich gesichert;
- die installierte Software-Version ist unter `Settings -> Software` notiert;
- für den aktuell geprüften Zielstand: Software `3.29.1.0`;
- Zuordnung laut offizieller SDK-Liste: Paper-Pro-Code `ferrari` → SDK/OS `6.0.112`;
- erwartete x86_64-Datei: `remarkable-production-image-6.0.112-ferrari-public-x86_64-toolchain.sh`;
- der exakt passende `ferrari`-SDK für diese Paper-Pro-OS-Version liegt auf einem Linux-x86_64-Host vor;
- ein künstlicher Testbuild und ein Rückkehrplan zu Xochitl sind vorbereitet;
- der Nutzer bestätigt den Werksreset, die Boot-Warnung und die geschwächte Gerätesicherheit.

## Manuelle Schritte nach Freigabe

1. Entwickler-Modus am Gerät unter `General -> Paper Tablet -> Software -> Advanced -> Developer Mode` aktivieren.
2. Den Werksreset abwarten und die Notizen erst nach geprüfter Synchronisierung wiederherstellen.
3. Verbindungsdaten ausschließlich auf dem Entwicklungsrechner verwenden; keine Passwörter committen.
4. SDK-Umgebung laden und `paper-pro-app/` mit CMake bauen.
5. Den E-Ink-Start nur nach erfolgreichem Build manuell mit `QT_QUICK_BACKEND=epaper ./remarkable_ai_notebook -platform epaper` prüfen.
6. Nur den künstlichen App-Build über die offiziell dokumentierte USB-/SSH-Verbindung übertragen.
7. App isoliert starten; Xochitl nicht dauerhaft ersetzen.
8. Mit einer künstlichen Testseite prüfen: Auswahl, Mock-Antwort, Fortsetzungsseite, Reset und Originalschutz.
9. Testbefund und OS-/SDK-Version dokumentieren, bevor irgendeine Backend-Anbindung betrachtet wird.

## Backend-Grenze

Der lokale Mock bleibt auf Loopback. Eine Bindung an WLAN-/LAN-Adressen wird ohne `BACKEND_DEVICE_TOKEN` und ohne vorgeschaltete TLS-Terminierung abgelehnt. `BACKEND_TLS_TERMINATED=1` ist nur eine Bestätigung eines vorhandenen Reverse-Proxys und aktiviert selbst kein TLS.

In diesem Korrekturlauf wurden kein SDK heruntergeladen, kein WSL2 eingerichtet, kein Build ausgeführt und keine Geräteinstallation vorgenommen.

## Abbruchkriterien

Nicht installieren bei fehlendem Backup, unbekannter OS-Version, nicht passendem SDK, sichtbarem Datenverlust, unklarem Wiederherstellungsweg oder wenn die Originalseite verändert werden müsste.
