#!/bin/sh
# Temporary foreground session. Invoke manually from the unpacked test package.
set -u

directory=$(CDPATH='' cd -P "$(dirname "$0")" && pwd) || exit 1
app="$directory/remarkable_ai_notebook"
if [ ! -f "$app" ] || [ ! -x "$app" ]; then
    printf '%s\n' 'Testprogramm fehlt oder ist nicht ausführbar.' >&2
    exit 1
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

set -- -platform epaper
if [ "${KI_NOTEBOOK_EVDEV_TABLET:-0}" = 1 ]; then
    set -- "$@" -plugin evdevtablet
fi
KI_NOTEBOOK_SIDECAR=1 QT_QUICK_BACKEND=epaper "$app" "$@" </dev/null &
app_pid=$!
wait "$app_pid"
status=$?
app_pid=
exit "$status"
