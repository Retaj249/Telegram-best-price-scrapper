#!/bin/sh
set -eu
umask 077
# Only this container owns display 99. A forced stop can leave stale locks.
rm -f /tmp/accuup-url /tmp/.X99-lock /tmp/.X11-unix/X99
Xvfb "$DISPLAY" -screen 0 1360x940x24 -nolisten tcp -noreset &
display_pid=$!
while [ ! -S /tmp/.X11-unix/X99 ]; do
    kill -0 "$display_pid"
    sleep 0.1
done
x11vnc -display "$DISPLAY" -localhost -listen 127.0.0.1 -no6 -rfbport 5900 -forever -shared -nopw -noclipboard -quiet &
vnc_pid=$!
echo "$vnc_pid" > /tmp/display.pid
"$@" &
app_pid=$!
trap 'kill -TERM "$app_pid" 2>/dev/null || true; wait "$app_pid" || true' TERM INT
status=0
wait "$app_pid" || status=$?
kill "$vnc_pid" "$display_pid" 2>/dev/null || true
wait || true
exit "$status"
