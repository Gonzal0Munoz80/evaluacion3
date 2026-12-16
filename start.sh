#!/bin/sh
set -eu

PROJECT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$PROJECT_DIR"

if [ -n "${RAILWAY_ENVIRONMENT:-}" ] && \
   [ -z "${RAILWAY_VOLUME_MOUNT_PATH:-}" ]; then
    echo "Railway requiere un volumen persistente montado." >&2
    exit 1
fi

if [ -n "${RAILWAY_VOLUME_MOUNT_PATH:-}" ]; then
    DATA_DIR="$RAILWAY_VOLUME_MOUNT_PATH"
    mkdir -p "$DATA_DIR/media"

    if [ ! -f "$DATA_DIR/db.sqlite3" ] && [ -f "$PROJECT_DIR/db.sqlite3" ]; then
        cp "$PROJECT_DIR/db.sqlite3" "$DATA_DIR/db.sqlite3"
    fi

    if [ -d "$PROJECT_DIR/media" ] && \
       [ ! -f "$DATA_DIR/.initial_media_copied" ]; then
        cp -R "$PROJECT_DIR/media/." "$DATA_DIR/media/"
        touch "$DATA_DIR/.initial_media_copied"
    fi
fi

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 1
