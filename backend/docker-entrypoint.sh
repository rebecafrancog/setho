#!/bin/sh
# Roda toda vez que o contêiner do backend liga.
# "set -e": se um comando falhar, o contêiner para (em vez de seguir quebrado).
set -e

# 1. Cria/atualiza as tabelas do banco (migrações em migrations/).
if [ "$RUN_MIGRATIONS" = "1" ]; then
  echo "[setho] Aplicando migrações do banco..."
  flask --app app db upgrade
fi

# 2. Contas e ONGs de demonstração (o seed não duplica o que já existe).
if [ "$SEED_DEMO" = "1" ]; then
  echo "[setho] Criando dados de demonstração..."
  python seed.py
fi

# 3. Sobe a API com o gunicorn, servidor de produção para Python.
#    - 0.0.0.0: dentro do contêiner precisa escutar "em todas as interfaces"
#      para receber pedidos de fora dele. Quem decide se o mundo enxerga a
#      porta é o docker-compose.yml (lá ela fica presa ao 127.0.0.1).
#    - 1 processo com 8 threads: os limites de login e de IA ficam na memória
#      do processo; com vários processos, cada um teria a sua contagem.
#    - "exec": o gunicorn assume o lugar deste script e recebe direto o
#      sinal de desligar do Docker (para com elegância em "docker compose down").
#    - PORT: hospedagens como o Render escolhem a porta e avisam por esta
#      variável; sem ela (Docker local), usa 5000.
PORT="${PORT:-5000}"
echo "[setho] Iniciando a API na porta $PORT..."
exec gunicorn --bind "0.0.0.0:$PORT" --workers 1 --threads 8 --timeout 60 --access-logfile - app:app
