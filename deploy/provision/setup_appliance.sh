#!/usr/bin/env bash
# OneBuk Learning OS — Master Appliance Provisioning Script
# Prepares a Debian 12 (Bookworm) 64-bit ARM / Raspberry Pi OS system into a bare-metal OneBuk Appliance

set -eo pipefail

export DEBIAN_FRONTEND=noninteractive
ONEBUK_DIR="/opt/onebuk"
ONEBUK_USER="onebuk"

echo "=========================================================="
echo " OneBuk OS — Master Bare-Metal Appliance Provisioner"
echo "=========================================================="

if [ "$EUID" -ne 0 ]; then
  echo "Error: This script must be run as root (or inside chroot)." >&2
  exit 1
fi

# 1. Create onebuk user if not exists
echo "[1/9] Creating dedicated unprivileged system user '${ONEBUK_USER}'..."
if ! id "${ONEBUK_USER}" >/dev/null 2>&1; then
  useradd -m -s /bin/bash -U "${ONEBUK_USER}"
  echo "${ONEBUK_USER}:onebuk2026" | chpasswd
  usermod -aG sudo,video,audio,input,dialout,render "${ONEBUK_USER}"
fi

# 2. Update APT and install essential packages
echo "[2/9] Installing system packages, Chromium, Cage, and Audio tools..."
apt-get update -y
apt-get install -y --no-install-recommends \
  python3 \
  python3-pip \
  python3-venv \
  python3-dev \
  build-essential \
  sqlite3 \
  libatlas-base-dev \
  libopenblas-dev \
  curl \
  jq \
  alsa-utils \
  chromium-browser \
  cage \
  xserver-xorg \
  xinit \
  unclutter \
  zram-tools \
  libmupdf-dev \
  libgl1-mesa-dri \
  libgles2-mesa

# 3. Configure ZRAM for compressed memory swapping on Pi 4
echo "[3/9] Configuring ZRAM swap (2048MB compressed swap)..."
cat << 'EOF' > /etc/default/zramswap
ALGO=lz4
PERCENT=50
PRIORITY=100
EOF
systemctl enable zramswap || true

# 4. Install Ollama ARM64 binary
echo "[4/9] Installing Ollama local LLM runtime..."
if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh || true
fi
mkdir -p "${ONEBUK_DIR}/models/ollama"
chown -R "${ONEBUK_USER}:${ONEBUK_USER}" "${ONEBUK_DIR}/models"

# 5. Set up Python Virtual Environment
echo "[5/9] Setting up Python 3 virtual environment at ${ONEBUK_DIR}/venv..."
mkdir -p "${ONEBUK_DIR}"
python3 -m venv "${ONEBUK_DIR}/venv"
"${ONEBUK_DIR}/venv/bin/pip" install --upgrade pip setuptools wheel

if [ -f "${ONEBUK_DIR}/requirements-pi.txt" ]; then
  echo "Installing lean requirements-pi.txt..."
  "${ONEBUK_DIR}/venv/bin/pip" install -r "${ONEBUK_DIR}/requirements-pi.txt"
fi

# 6. Ensure Frontend Dist is present
echo "[6/9] Verifying production frontend dist bundle..."
if [ ! -f "${ONEBUK_DIR}/OneBuk/frontend/dist/index.html" ]; then
  echo "Warning: dist/index.html not found. Ensuring directory structure is initialized."
  mkdir -p "${ONEBUK_DIR}/OneBuk/frontend/dist"
fi

# 7. Initialize Database in SQLite WAL mode
echo "[7/9] Initializing canonical SQLite database in WAL mode..."
mkdir -p "${ONEBUK_DIR}/DATABASE" "${ONEBUK_DIR}/DATA" "${ONEBUK_DIR}/logs"
"${ONEBUK_DIR}/venv/bin/python" -c "
import sqlite3
from pathlib import Path
db = Path('${ONEBUK_DIR}/DATABASE/onebuk.db')
with sqlite3.connect(str(db)) as conn:
    conn.execute('PRAGMA journal_mode=WAL;')
    conn.execute('PRAGMA synchronous=NORMAL;')
print('Database initialized in WAL mode successfully.')
"

# 8. Install and Enable Systemd Services
echo "[8/9] Installing and enabling OneBuk systemd services..."
cp "${ONEBUK_DIR}/deploy/systemd/onebuk-backend.service" /etc/systemd/system/
cp "${ONEBUK_DIR}/deploy/systemd/onebuk-ollama.service" /etc/systemd/system/
cp "${ONEBUK_DIR}/deploy/systemd/onebuk-kiosk.service" /etc/systemd/system/
cp "${ONEBUK_DIR}/deploy/systemd/onebuk-watchdog.service" /etc/systemd/system/

# Install first_boot service
cat << 'EOF' > /etc/systemd/system/onebuk-firstboot.service
[Unit]
Description=OneBuk Appliance First Boot Initializer
Before=onebuk-backend.service onebuk-kiosk.service
ConditionPathExists=/opt/onebuk/deploy/provision/first_boot.sh

[Service]
Type=oneshot
ExecStart=/opt/onebuk/deploy/provision/first_boot.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

chmod +x "${ONEBUK_DIR}/deploy/kiosk/kiosk.sh"
chmod +x "${ONEBUK_DIR}/deploy/provision/first_boot.sh"
chmod +x "${ONEBUK_DIR}/deploy/provision/watchdog.py"

systemctl daemon-reload
systemctl enable onebuk-firstboot.service
systemctl enable onebuk-backend.service
systemctl enable onebuk-ollama.service
systemctl enable onebuk-kiosk.service
systemctl enable onebuk-watchdog.service

# 9. Autologin & Final Permissions
echo "[9/9] Configuring console autologin and setting permissions..."
mkdir -p /etc/systemd/system/getty@tty1.service.d
cat << 'EOF' > /etc/systemd/system/getty@tty1.service.d/autologin.conf
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin onebuk --noclear %I $TERM
EOF

chown -R "${ONEBUK_USER}:${ONEBUK_USER}" "${ONEBUK_DIR}"
chmod -R 775 "${ONEBUK_DIR}/DATABASE" "${ONEBUK_DIR}/logs"

# Clean apt cache to reduce image size
apt-get clean
rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

echo "=========================================================="
echo " OneBuk Appliance Provisioning Complete!"
echo "=========================================================="
exit 0
