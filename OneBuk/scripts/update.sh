#!/bin/bash
# Pull latest OneBuk code (if using git) and rebuild frontend.
# Run after making changes to the codebase.

set -e
ONEBUK_DIR="/home/pi/onebuk"

echo "=== OneBuk Update ==="

# Backup first
echo "[1/4] Creating backup..."
bash "$ONEBUK_DIR/scripts/backup.sh"

# Rebuild frontend
echo "[2/4] Rebuilding frontend..."
bash "$ONEBUK_DIR/scripts/build_frontend.sh"

# Restart backend to pick up any Python changes
echo "[3/4] Restarting backend..."
sudo systemctl restart onebuk-backend

echo "[4/4] Waiting for service to start..."
sleep 8
curl -sf http://localhost:8000/api/health && echo " ✓ Backend healthy" || echo " ✗ Backend not responding"

PI_IP=$(hostname -I | awk '{print $1}')
echo ""
echo "Update complete. Open http://$PI_IP on any device."
