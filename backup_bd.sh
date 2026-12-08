#!/bin/bash
set -e

ENV_FILE=".env"
DB_NAME=$(grep "^DB_NAME=" "$ENV_FILE" | cut -d '=' -f2-)
DB_USER=$(grep "^DB_USER=" "$ENV_FILE" | cut -d '=' -f2-)
DB_PASSWORD=$(grep "^DB_PASSWORD=" "$ENV_FILE" | cut -d '=' -f2-)
DB_HOST=$(grep "^DB_HOST=" "$ENV_FILE" | cut -d '=' -f2-)
DB_PORT=$(grep "^DB_PORT=" "$ENV_FILE" | cut -d '=' -f2-)

mkdir -p backup

DATA=$(date +%Y%m%d_%H%M%S)
FISIER="backup/backup_${DATA}.sql"

TABELE=$(PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT tablename FROM pg_tables WHERE tablename LIKE 'magazin_%';")

ARGUMENTE_TABELE=""
for TABEL in $TABELE; do
    ARGUMENTE_TABELE="$ARGUMENTE_TABELE -t $TABEL"
done

PGPASSWORD="$DB_PASSWORD" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" --data-only --column-inserts $ARGUMENTE_TABELE > "$FISIER"

echo "backup salvat in $FISIER"
