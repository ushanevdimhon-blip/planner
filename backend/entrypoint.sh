#!/bin/sh
set -e

alembic upgrade head
python -m scripts.seed_roles
python -m scripts.bootstrap_admin   # идемпотентно; при ошибке настройки контейнер не стартует

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
