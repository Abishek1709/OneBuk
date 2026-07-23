#!/bin/bash
# Creates a timestamped backup of the OneBuk database and model.
# Safe to run at any time — does not stop the service.

set -e
BACKUP_DIR="/home/pi/onebuk_backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DEST="$BACKUP_DIR/onebuk_$TIMESTAMP"
mkdir -p "$DEST"

echo "=== OneBuk Backup: $TIMESTAMP ==="

# Database — SQLite safe copy using sqlite3 .backup command
echo "[1/3] Backing up database..."
sqlite3 /home/pi/onebuk/backend/onebuk.db ".backup $DEST/onebuk.db"
echo "      → $DEST/onebuk.db"

# Config
echo "[2/3] Backing up config..."
cp /home/pi/onebuk/backend/config.py "$DEST/" 2>/dev/null || true
cp /home/pi/onebuk/backend/.env "$DEST/" 2>/dev/null || true

# Metadata file
echo "[3/3] Writing metadata..."
cat > "$DEST/backup_info.txt" << INFO
OneBuk Backup
Timestamp: $TIMESTAMP
Pi hostname: $(hostname)
Pi IP: $(hostname -I | awk '{print $1}')
DB size: $(du -sh /home/pi/onebuk/backend/onebuk.db | cut -f1)
Students: $(sqlite3 /home/pi/onebuk/backend/onebuk.db "SELECT COUNT(*) FROM students;")
Sessions: $(sqlite3 /home/pi/onebuk/backend/onebuk.db "SELECT COUNT(*) FROM sessions;")
INFO

# Compress
tar -czf "$BACKUP_DIR/onebuk_$TIMESTAMP.tar.gz" -C "$BACKUP_DIR" "onebuk_$TIMESTAMP"
rm -rf "$DEST"

echo ""
echo "Backup saved: $BACKUP_DIR/onebuk_$TIMESTAMP.tar.gz"

# Keep only the last 10 backups
cd "$BACKUP_DIR"
ls -t *.tar.gz 2>/dev/null | tail -n +11 | xargs rm -f 2>/dev/null || true
echo "Old backups pruned. Kept: $(ls *.tar.gz 2>/dev/null | wc -l) backups"
