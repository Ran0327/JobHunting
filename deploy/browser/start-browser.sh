#!/usr/bin/env bash
set -e

export DISPLAY=:99
mkdir -p /data/chrome
rm -f /data/chrome/SingletonLock /data/chrome/SingletonSocket /data/chrome/SingletonCookie

Xvfb :99 -screen 0 1440x900x24 -ac +extension RANDR &
sleep 1

x11vnc -display :99 -forever -shared -nopw -rfbport 5900 -quiet &
websockify --web=/usr/share/novnc 6080 127.0.0.1:5900 &

CHROME_BIN="$(find /ms-playwright -type f -name chrome | head -n 1)"
if [ -z "$CHROME_BIN" ]; then
  CHROME_BIN="$(command -v chromium || command -v chromium-browser || command -v google-chrome)"
fi

"$CHROME_BIN" \
  --no-sandbox \
  --disable-dev-shm-usage \
  --disable-gpu \
  --remote-debugging-port=9221 \
  --remote-allow-origins=* \
  --user-data-dir=/data/chrome \
  --window-size=1440,900 \
  --no-first-run \
  --no-default-browser-check \
  about:blank &
CHROME_PID=$!

sleep 2
socat TCP-LISTEN:9222,fork,reuseaddr TCP:127.0.0.1:9221 &

wait "$CHROME_PID"
