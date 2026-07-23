#!/bin/bash
# Restores OneBuk database from a backup archive.
# Usage: bash scripts/restore.sh /path/to/onebuk_20241028_120000.tar.gz

set -e
BACKUP_FILE="$1"
if [ -z "$BACKUP_FILE" ] || [ ! -f "$BACKUP_FILE" ]; then
  echo "Usage: bash restore.sh <backup_file.tar.gz>"
  echo "Available backups:"
  ls /home/pi/onebuk_backups/*.tar.gz 2>/dev/null || echo "  (none)"
  exit 1
fi

echo "=== OneBuk Restore ==="
echo "Source: $BACKUP_FILE"
echo "WARNING: This will REPLACE the current database. Students, sessions, and"
echo "         mastery data will be restored to the backup point."
read -p "Continue? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then echo "Aborted."; exit 0; fi

TMPDIR=$(mktemp -d)
tar -xzf "$BACKUP_FILE" -C "$TMPDIR"
EXTRACTED=$(ls "$TMPDIR")

# Stop backend
sudo systemctl stop onebuk-backend

# Restore database
cp "$TMPDIR/$EXTRACTED/onebuk.db" /home/pi/onebuk/backend/onebuk.db
echo "Database restored."

# Restart backend
sudo systemctl start onebuk-backend
rm -rf "$TMPDIR"

echo "Restore complete. OneBuk is restarting."
sleep 3
sudo systemctl status onebuk-backend --no-pager | head -5
