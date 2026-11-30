# Imagem do frontend do SETHO (Next.js).
# Normalmente quem monta é o docker-compose.yml da raiz do projeto.
#
# Build em 3 ESTÁGIOS ("multi-stage"): cada estágio é uma imagem temporária.
# A imagem final leva só o resultado do build, sem node_modules inteiro nem
# ferramentas de desenvolvimento: fica bem menor.

# ---------- Estágio 1: instalar as dependências ----------
FROM node:24-alpine AS deps
WORKDIR /app
# Primeiro só os arquivos de dependências (aproveita o cache das camadas).
COPY package.json package-lock.json .npmrc ./
# "npm ci": instala exatamente as versões do package-lock.json.
RUN npm ci

# ---------- Estágio 2: gerar o build de produção ----------
FROM node:24-alpine AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# O endereço da API entra no código NA HORA DO BUILD (variáveis NEXT_PUBLIC_*
# viram texto no JavaScript que vai para o navegador). Por isso é um
# "argumento de build", e não uma variável de quando o contêiner roda.
# É o endereço que o NAVEGADOR usa para chamar a API.
ARG NEXT_PUBLIC_API_URL=http://localhost:5000
# ID do cliente OAuth do Google (não é segredo). Vazio = sem "Entrar com Google".
ARG NEXT_PUBLIC_GOOGLE_CLIENT_ID=
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_PUBLIC_GOOGLE_CLIENT_ID=$NEXT_PUBLIC_GOOGLE_CLIENT_ID \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# ---------- Estágio 3: a imagem final, que roda o site ----------
FROM node:24-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=5173 \
    HOSTNAME=0.0.0.0
# O build "standalone" (next.config.ts) traz um server.js pronto + o mínimo
# de node_modules. Os arquivos estáticos e a pasta public vão à parte.
# "node" é um usuário comum que já existe na imagem: não rodar como root.
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 5173
CMD ["node", "server.js"]
