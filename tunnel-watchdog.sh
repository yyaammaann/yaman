#!/usr/bin/env bash
# YAMAN tunnel watchdog — restarts cloudflared if it dies.
# Run: ./tunnel-watchdog.sh &  (or via launchd LaunchAgent for true persistence)
set -u

LOG=/tmp/cf-tunnel.log
URL_FILE=/tmp/cf-tunnel.url

start_tunnel() {
  : > "$LOG"
  ~/bin/cloudflared tunnel --no-autoupdate --url http://localhost:8000 \
    >> "$LOG" 2>&1 &
  local pid=$!
  echo "$pid" > /tmp/cf-tunnel.pid

  # Wait up to 15 s for URL to appear
  for _ in $(seq 1 15); do
    sleep 1
    local url
    url=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1)
    if [ -n "$url" ]; then
      echo "$url" > "$URL_FILE"
      echo "[$(date '+%H:%M:%S')] tunnel up → $url"
      return 0
    fi
  done
  echo "[$(date '+%H:%M:%S')] tunnel failed to expose URL"
  return 1
}

while true; do
  # Ensure local app is up before starting tunnel
  if ! curl -fsS -m 3 http://localhost:8000/ > /dev/null 2>&1; then
    echo "[$(date '+%H:%M:%S')] local app not responding on :8000, waiting…"
    sleep 5
    continue
  fi

  if [ -f /tmp/cf-tunnel.pid ] && kill -0 "$(cat /tmp/cf-tunnel.pid)" 2>/dev/null; then
    sleep 10
    continue
  fi

  start_tunnel || sleep 5
done
