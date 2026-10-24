#!/usr/bin/env bash
# OneBuk Learning OS — Fullscreen Kiosk Launcher Script
# Designed for Raspberry Pi 4 Model B (Wayland Cage / X11 Chromium)

set -eo pipefail

export DISPLAY="${DISPLAY:-:0}"
URL="http://127.0.0.1:8000"

echo "[OneBuk Kiosk] Waiting for backend server at ${URL}/api/health..."
MAX_RETRIES=45
COUNT=0

while [ $COUNT -lt $MAX_RETRIES ]; do
  if curl -s -f "${URL}/api/health" > /dev/null 2>&1; then
    echo "[OneBuk Kiosk] Backend is online!"
    break
  fi
  sleep 1
  COUNT=$((COUNT + 1))
done

if [ $COUNT -ge $MAX_RETRIES ]; then
  echo "[OneBuk Kiosk] Backend timeout reached. Launching browser anyway..."
fi

# Disable screensaver and display power management under X11 if present
if command -v xset > /dev/null 2>&1; then
  xset s off || true
  xset -dpms || true
  xset s noblank || true
fi

# Hide mouse cursor when idle under X11
if command -v unclutter > /dev/null 2>&1; then
  unclutter -idle 3 -root &
fi

# Clean up previous crashed session locks
rm -rf ~/.config/chromium/Singleton* 2>/dev/null || true

# Chromium Kiosk Optimization Flags for Raspberry Pi 4 (Broadcom VideoCore VI)
CHROMIUM_FLAGS=(
  --kiosk
  --noerrdialogs
  --disable-infobars
  --disable-session-crashed-bubble
  --check-for-update-interval=31536000
  --disable-features=TranslateUI
  --disable-pinch
  --overscroll-history-navigation=0
  --no-first-run
  --fast
  --fast-start
  --enable-gpu-rasterization
  --enable-zero-copy
  --ignore-gpu-blocklist
  --enable-features=VaapiVideoDecoder
  --autoplay-policy=no-user-gesture-required
  --disk-cache-dir=/tmp/chromium-cache
  --disk-cache-size=104857600
  --incognito
  --app="${URL}"
)

# Launch via Cage (Wayland Kiosk Compositor) if available, otherwise direct Chromium
if command -v cage > /dev/null 2>&1 && [ -z "$DISPLAY_X11_ONLY" ]; then
  echo "[OneBuk Kiosk] Starting via Cage Wayland compositor..."
  exec cage -s -- chromium-browser "${CHROMIUM_FLAGS[@]}"
else
  echo "[OneBuk Kiosk] Starting direct Chromium..."
  exec chromium-browser "${CHROMIUM_FLAGS[@]}"
fi
