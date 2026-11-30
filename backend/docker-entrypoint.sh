#!/bin/sh
set -e

if [ "$RUN_MIGRATIONS" = "1" ]; then
  echo "[setho] Aplicando migrações do banco..."
  flask --app app db upgrade
fi

if [ "$SEED_DEMO" = "1" ]; then
  echo "[setho] Criando dados de demonstração..."
  python seed.py
fi

PORT="${PORT:-5000}"
echo "[setho] Iniciando a API na porta $PORT..."
exec gunicorn --bind "0.0.0.0:$PORT" --workers 1 --threads 8 --timeout 60 --access-logfile - app:app
