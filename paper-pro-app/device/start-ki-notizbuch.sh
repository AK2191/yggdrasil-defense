#!/bin/sh
# Temporary foreground session. Invoke manually from the unpacked test package.
set -u

directory=$(CDPATH='' cd -P "$(dirname "$0")" && pwd) || exit 1
app="$directory/remarkable_ai_notebook"
if [ ! -f "$app" ] || [ ! -x "$app" ]; then
    printf '%s\n' 'Testprogramm fehlt oder ist nicht ausführbar.' >&2
    exit 1
fi

tablet_plugin=
if [ "${KI_NOTEBOOK_EVDEV_TABLET:-0}" = 1 ]; then
    tablet_plugin=evdevtablet
    tablet_device=${KI_NOTEBOOK_EVDEV_TABLET_DEVICE:-}
    if [ -n "$tablet_device" ]; then
        case "$tablet_device" in
            /dev/input/event*) event_number=${tablet_device#/dev/input/event} ;;
            *) event_number= ;;
        esac
        case "$event_number" in
            ''|*[!0-9]*)
                printf '%s\n' 'Für die Stiftdiagnose ist ein bestätigter /dev/input/event-Knoten erforderlich.' >&2
                exit 2
                ;;
        esac
        if [ ! -c "$tablet_device" ] || [ ! -r "$tablet_device" ]; then
            printf '%s\n' 'Der gewählte Eingabeknoten ist kein lesbares Zeichengerät.' >&2
            exit 2
        fi
        tablet_plugin="$tablet_plugin:$tablet_device"
    fi
fi

lock="${TMPDIR:-/tmp}/ki-notizbuch-sidecar.lock"
if ! mkdir "$lock"; then
    printf '%s\n' 'Die Begleitapp ist bereits gestartet oder die Sitzungssperre besteht noch.' >&2
    exit 1
fi

restore=0
app_pid=
cleanup() {
    status=$?
    trap - 0
    trap '' HUP INT TERM
    if [ -n "$app_pid" ]; then
        kill -TERM "$app_pid" 2>/dev/null || :
        wait "$app_pid" 2>/dev/null || :
    fi
    if [ "$restore" -eq 1 ]; then
        if systemctl start xochitl && systemctl is-active --quiet xochitl; then
            printf '%s\n' 'Xochitl ist aktiv.'
        else
            printf '%s\n' 'Xochitl konnte nicht bestätigt werden. Manuell wieder starten.' >&2
            status=70
        fi
    fi
    rmdir "$lock" || status=70
    exit "$status"
}
trap cleanup 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

if ! systemctl is-active --quiet xochitl; then
    printf '%s\n' 'Vor dem Test muss Xochitl aktiv sein.' >&2
    exit 1
fi
restore=1
systemctl stop xochitl || exit 1

(
    if [ -n "$tablet_plugin" ]; then
        export QT_QPA_GENERIC_PLUGINS="$tablet_plugin"
    fi
    if [ "${KI_NOTEBOOK_INPUT_DIAGNOSTICS:-0}" = 1 ]; then
        export QT_LOGGING_RULES="${QT_LOGGING_RULES:+$QT_LOGGING_RULES
}qt.qpa.input=true
qt.qpa.input.*=true"
    fi
    export KI_NOTEBOOK_SIDECAR=1 QT_QUICK_BACKEND=epaper
    exec "$app" -platform epaper
) </dev/null &
app_pid=$!
wait "$app_pid"
status=$?
app_pid=
exit "$status"
