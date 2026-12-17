#!/bin/sh
# Tägliches Backup (Datenbank + Uploads). Per Cron:  0 3 * * *  /srv/eyup-sultan/app/deploy/backup.sh
# Backups enthalten Mitgliedsanträge (IBAN, Unterschriften) -> nur verschlüsselt außer Haus lagern!
set -eu
DATA=/srv/eyup-sultan/data
ZIEL=/srv/eyup-sultan/backups
STAMP=$(date +%Y-%m-%d)
mkdir -p "$ZIEL"
chmod 700 "$ZIEL"
sqlite3 "$DATA/db.sqlite3" ".backup '$ZIEL/db-$STAMP.sqlite3'"
tar -czf "$ZIEL/dateien-$STAMP.tar.gz" -C "$DATA" media private_media
chmod 600 "$ZIEL"/*
# Backups älter als 30 Tage löschen
find "$ZIEL" -type f -mtime +30 -delete
