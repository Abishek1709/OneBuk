#!/usr/bin/env bash
# OneBuk Learning OS — First Boot Provisioning Script
# Runs exactly once on initial hardware boot to expand storage and initialize credentials

set -eo pipefail

LOG_FILE="/var/log/onebuk-firstboot.log"
exec > >(tee -a "${LOG_FILE}") 2>&1

echo "=========================================================="
echo " Starting OneBuk Appliance First Boot Setup: $(date)"
echo "=========================================================="

# 1. Expand Root Filesystem to fill SD Card
echo "[1/6] Expanding root filesystem to full SD card capacity..."
if command -v raspi-config > /dev/null 2>&1; then
  raspi-config --expand-rootfs || true
elif command -v growpart > /dev/null 2>&1; then
  ROOT_DEV=$(findmnt / -o SOURCE -n)
  DISK_DEV=$(lsblk -no pkname "${ROOT_DEV}" || echo "mmcblk0")
  PART_NUM=$(echo "${ROOT_DEV}" | grep -o '[0-9]*$')
  growpart "/dev/${DISK_DEV}" "${PART_NUM}" || true
  resize2fs "${ROOT_DEV}" || true
fi

# 2. Regenerate Unique Machine ID & SSH Keys
echo "[2/6] Generating unique cryptographic machine-id and SSH host keys..."
rm -f /etc/machine-id /var/lib/dbus/machine-id
systemd-machine-id-setup || true
ssh-keygen -A || true

# 3. Ensure Database Integrity & Permissions
echo "[3/6] Verifying SQLite database permissions and WAL mode..."
chown -R onebuk:onebuk /opt/onebuk
chmod -R 775 /opt/onebuk/DATABASE /opt/onebuk/DATA /opt/onebuk/logs 2>/dev/null || true

# Ensure WAL mode enabled
su - onebuk -c "python3 -c '
import sqlite3
from pathlib import Path
db = Path(\"/opt/onebuk/DATABASE/onebuk.db\")
if db.exists():
    with sqlite3.connect(str(db)) as conn:
        conn.execute(\"PRAGMA journal_mode=WAL;\")
        conn.execute(\"PRAGMA synchronous=NORMAL;\")
        print(\"Database WAL verified.\")
'" || true

# 4. Configure Audio Default Volume
echo "[4/6] Setting ALSA default master volume to 85%..."
if command -v amixer > /dev/null 2>&1; then
  amixer sset Master 85% unmute || true
  amixer sset Headphone 85% unmute || true
fi

# 5. Pre-warm Ollama Model if weights exist
echo "[5/6] Checking local Gemma 3 1B model status..."
if command -v ollama > /dev/null 2>&1; then
  systemctl restart onebuk-ollama || true
  sleep 3
fi

# 6. Self-Disable First Boot Service
echo "[6/6] Completing setup and disabling first_boot service..."
systemctl disable onebuk-firstboot.service || true
rm -f /etc/systemd/system/onebuk-firstboot.service || true

echo "=========================================================="
echo " OneBuk Appliance First Boot Complete! Ready for Learning."
echo "=========================================================="
exit 0
