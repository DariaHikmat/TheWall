#!/bin/sh
set -eu

echo "Initializing The Wall database..."

python -c "from app import initialize; initialize()"

echo "Database initialized. Starting Gunicorn..."

exec gunicorn \
    --bind 0.0.0.0:8080 \
    --workers 2 \
    --threads 2 \
    --timeout 30 \
    app:app