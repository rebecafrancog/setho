# Imagem do backend do SETHO (API Flask).
# Montar sozinha:   docker build -t setho-backend ./backend
# Normalmente quem monta é o docker-compose.yml da raiz do projeto.

# 1. Ponto de partida: Linux mínimo (Debian "slim") com Python 3.12 instalado.
FROM python:3.12-slim

# 2. Python sem arquivos .pyc e com saída imediata no log (sem "buffer"):
#    assim o "docker compose logs" mostra tudo na hora, inclusive o código de
#    recuperação de senha quando não há e-mail configurado.
#    PIP_ROOT_USER_ACTION=ignore: o aviso do pip sobre instalar como root não
#    se aplica a um contêiner (não há outro Python no sistema para bagunçar).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_ROOT_USER_ACTION=ignore

# 3. Pasta de trabalho dentro da imagem (como um "cd /app").
WORKDIR /app

# 4. Primeiro SÓ a lista de dependências, depois o pip install.
#    O Docker guarda cada passo em cache ("camadas"): enquanto o
#    requirements.txt não mudar, ele reaproveita esta etapa, que é a mais
#    demorada, e o build fica muito mais rápido.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Agora o código (o que está no .dockerignore fica de fora).
COPY . .

# 6. Garante quebras de linha do Linux no script (o Git no Windows pode
#    trocar por CRLF, e aí o Linux não consegue executar) e o torna executável.
RUN sed -i 's/\r$//' docker-entrypoint.sh && chmod +x docker-entrypoint.sh

# 7. Segurança: não rodar como "root" (administrador) dentro do contêiner.
#    /data é onde fica o banco SQLite do modo demonstração.
RUN useradd --create-home setho && mkdir -p /data && chown setho /data
USER setho

# 8. Documenta a porta que a API usa (quem publica é o docker-compose.yml).
EXPOSE 5000

# 9. O Docker pergunta a cada 10 s se a API está viva (rota /health).
#    Usa a mesma porta do servidor: PORT (Render) ou 5000 (Docker local).
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD sh -c 'python -c "import sys, urllib.request; urllib.request.urlopen(sys.argv[1], timeout=4)" "http://127.0.0.1:${PORT:-5000}/health"'

# 10. O que roda quando o contêiner liga.
ENTRYPOINT ["./docker-entrypoint.sh"]
