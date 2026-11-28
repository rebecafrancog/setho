# SETHO · juntos por um futuro melhor

Plataforma web que conecta **ONGs** a **doadores e voluntários**. As ONGs publicam necessidades, projetos e vagas de voluntariado. As pessoas encontram causas perto delas, doam e se inscrevem para ajudar. Um **Assistente de Escrita com IA** ajuda as ONGs a divulgar o próprio trabalho.

Projeto Integrador · Análise e Desenvolvimento de Sistemas.

---

## O problema

ONGs pequenas fazem um trabalho importante, mas têm pouca visibilidade. Elas não têm site próprio, equipe de comunicação nem verba de marketing. Do outro lado, muita gente quer ajudar e não sabe por onde começar, nem em quem confiar.

O SETHO reúne os dois lados num só lugar e dá às ONGs uma ferramenta de IA para escrever divulgações claras e atrativas.

## Funcionalidades

**Para quem quer ajudar (conta de usuário)**
- Buscar ONGs do **Brasil inteiro** por estado, cidade, bairro e causa (começa pelo estado de quem está logado), e favoritar as preferidas.
- Falar com a ONG pelo **WhatsApp** direto da página dela.
- Ver necessidades e projetos com meta e barra de progresso, e doar por **Pix direto para a ONG** (QR Code e copia e cola gerados com a chave Pix dela). ONGs sem chave Pix mostram um Pix **demonstrativo**, sem cobrança real.
- Encontrar vagas de voluntariado e se inscrever.
- Acompanhar as próprias doações, voluntariados e notificações.

**Para ONGs (conta de ONG)**
- Cadastro da ONG em 4 etapas, com **ajuda da IA** para escrever história, descrição, missão e principais necessidades.
- Edição do perfil (logo, capa, missão, história, principais necessidades e **chave Pix** para receber doações direto na conta da ONG), com **ajuda da IA** para melhorar ou corrigir os textos.
- Publicar e editar necessidades, projetos e vagas (com data de início e de término estimada), e **encerrar ou reabrir vagas**.
- Ver doações recebidas e voluntários inscritos (com o WhatsApp de cada um), e atualizar o status de cada inscrição.
- **Confirmar as doações por Pix**: a ONG confere o extrato do banco e marca cada Pix como recebido ou não recebido. Só as doações confirmadas contam na meta e nos totais.
- **Assistente de Escrita com IA:** cria posts para Instagram, WhatsApp ou site, revisa textos e reescreve descrições.

**Para todos**
- Cadastro, login, edição de perfil, troca de senha e **exclusão da própria conta** (LGPD), com a senha confirmada de novo. Voluntários se cadastram com **CPF** e ONGs com **CNPJ**: os dígitos verificadores são conferidos e o mesmo documento não pode ser usado em dois cadastros.
- **Endereço pelo CEP**: ao digitar o CEP, estado, cidade, bairro e endereço são preenchidos pelo [ViaCEP](https://viacep.com.br).
- **Recuperação de senha** por código enviado por **e-mail**, **SMS** (Twilio) ou pelo **WhatsApp** cadastrado na conta (API oficial da Meta ou Twilio). A tela só oferece as formas que o servidor tem configuradas.
- Selo **Apoiador SETHO** para quem apoia a manutenção da plataforma ([apoia.se/setho](https://apoia.se/setho)): na página **Seja Apoiador SETHO**, a pessoa informa o e-mail usado no Apoia.se e a equipe aprova o pedido pela **Área da equipe SETHO**, que também dá ou tira o selo de qualquer conta.
- Layout responsivo para celular e computador.

## Arquitetura

```mermaid
flowchart LR
    U[Navegador] --> F["Frontend<br/>Next.js + React<br/>porta 5173"]
    F -- "HTTP + JSON<br/>token JWT" --> B["Backend (API)<br/>Python + Flask<br/>porta 5000"]
    B -- SQLAlchemy --> D[("PostgreSQL<br/>Supabase")]
    B -- google-genai --> G["IA: Gemini<br/>(Google)"]
    B -- "SMTP / API" --> E["E-mail<br/>Gmail · Brevo"]
    F -. "consulta de CEP" .-> V["ViaCEP<br/>(API pública)"]
```

O frontend conversa com o backend e, para o CEP, com o ViaCEP (API pública, sem chave). É o backend que acessa o banco, a IA e o envio de e-mail. Assim as senhas e chaves ficam apenas no servidor, nunca no navegador.

| Camada | Tecnologias | Pasta |
| --- | --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui | [`frontend/`](frontend/) |
| Backend | Python, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-JWT-Extended | [`backend/`](backend/) |
| Banco de dados | PostgreSQL no Supabase (SQLite em memória nos testes e na demonstração) | [`backend/migrations/`](backend/migrations/) |
| IA | Gemini (`gemini-3.5-flash-lite`) via SDK `google-genai` | [`backend/ia_service.py`](backend/ia_service.py) |
| E-mail | Gmail (SMTP) e Brevo (API) | [`backend/email_service.py`](backend/email_service.py) |
| Testes | pytest (243 testes) | [`backend/tests/`](backend/tests/) |

## Inteligência Artificial

| Pergunta | Resposta |
| --- | --- |
| Qual recurso? | Um modelo de linguagem (LLM): Gemini, do Google |
| Qual problema? | ONGs pequenas não têm quem escreva sua comunicação; textos com erros ou pouco atrativos atraem menos doadores e voluntários |
| O que a IA faz? | No **painel da ONG**: **divulgar** (cria post para Instagram, WhatsApp ou site), **revisar** (corrige e explica cada correção) e **melhorar** (reescreve com mais clareza). No **cadastro da ONG** e em **Editar minha ONG**: melhora ou corrige história, descrição, missão e necessidades, cada uma no seu formato |
| Como é integrada? | Rotas `POST /api/ong/ia/escrever` (ONG logada), `POST /api/ong/ia/campo` (ONG logada, na tela Editar minha ONG, limitada a 30 pedidos por hora por ONG) e `POST /api/ong/ia/cadastro` (sem login, limitada a 10 pedidos por hora) → `ia_service.py` monta o pedido e chama o Gemini → a resposta volta para a tela |
| Resultado | Texto pronto para copiar, lista de alterações (antes, depois e motivo) e até 3 dicas de divulgação |

Técnicas usadas:
1. **Prompt de sistema** com regras fixas: não inventar números, datas ou depoimentos; português do Brasil; tratar as pessoas atendidas com dignidade.
2. **Contexto com dados reais**: nome, cidade, causa e missão da ONG vêm do banco, então o texto sai personalizado e verdadeiro.
3. **Saída estruturada**: a IA é obrigada a responder num formato JSON fixo (`texto`, `alteracoes`, `dicas`).
4. **Proteções**: limite de tamanho do texto, limite de uso na rota sem login, mensagens amigáveis para falhas e chave da IA guardada só no servidor.
5. **A pessoa decide**: a sugestão da IA só substitui o texto se a ONG clicar em "Usar este texto".

## Como rodar

**Pré-requisitos:** Python 3.11 ou mais novo, e Node.js 24.20 ou mais novo.

### 1. Instalar (só na primeira vez)

```powershell
# Backend
cd backend
python -m venv venv
.\venv\Scripts\pip install -r requirements-dev.txt
copy .env.example .env      # depois preencha o .env (veja abaixo)

# Frontend
cd ..\frontend
npm ci
```

### 2. Rodar a demonstração (sem internet e sem Supabase)

O banco fica na memória e já vem com contas e dados de exemplo. Os dados somem quando o backend é desligado.

**Terminal 1, backend:** no VS Code, `Ctrl+Shift+P` → **Tasks: Run Task** → *SETHO Backend (banco temporário em memória, sem Supabase)*.

**Terminal 2, frontend:**
```powershell
cd frontend
npm run dev
```

Abra **http://localhost:5173**.

### 3. Rodar com o banco do Supabase

Preencha `DATABASE_URL` e `JWT_SECRET_KEY` no `backend/.env` e rode:
```powershell
cd backend
.\venv\Scripts\flask.exe --app app db upgrade   # cria/atualiza as tabelas
.\venv\Scripts\python.exe seed.py               # contas de demonstração (opcional)
.\venv\Scripts\python.exe app.py
```

> Algumas redes (de faculdade ou empresa) bloqueiam a porta 5432 do PostgreSQL. Se der `connection timeout expired`, use outra rede ou o modo de demonstração.

### 4. Rodar com Docker (tudo com um comando)

Precisa só do [Docker Desktop](https://www.docker.com/products/docker-desktop/) aberto. Não é preciso instalar Python nem Node.

```powershell
docker compose up --build
```

Abra **http://localhost:5173**. Na primeira vez, o build demora alguns minutos. Nas próximas, é bem mais rápido, porque o Docker reaproveita as etapas que não mudaram.

| Comando | Para quê |
| --- | --- |
| `docker compose up --build` | Monta as imagens e liga o backend e o frontend |
| `docker compose up -d` | Liga em segundo plano (libera o terminal) |
| `docker compose logs -f backend` | Mostra o log da API (o código de recuperação de senha aparece aqui quando não há e-mail configurado) |
| `docker compose ps` | Mostra o que está rodando e se está saudável |
| `docker compose down` | Desliga (os dados de demonstração ficam guardados) |
| `docker compose down -v` | Desliga e apaga os dados de demonstração |

Esse é o **modo demonstração**: um banco SQLite guardado num volume do Docker, já com as contas de exemplo. Funciona sem internet; só a IA, o e-mail e a busca de CEP precisam dela. As chaves da IA e do e-mail são lidas do `backend/.env`, se ele existir.

Para usar o **banco do Supabase**, com o `backend/.env` preenchido:
```powershell
docker compose -f docker-compose.yml -f docker-compose.supabase.yml up --build
```
Nesse modo, nenhum dado de demonstração é criado. Para aplicar as migrações ao subir, acrescente `RUN_MIGRATIONS=1` no `backend/.env`.

| Arquivo | O que faz |
| --- | --- |
| [`backend/Dockerfile`](backend/Dockerfile) | Monta a imagem da API: Python 3.12 + dependências + código, rodando com o servidor gunicorn |
| [`backend/docker-entrypoint.sh`](backend/docker-entrypoint.sh) | Ao ligar: aplica as migrações, cria os dados de demonstração e sobe a API |
| [`frontend/Dockerfile`](frontend/Dockerfile) | Monta a imagem do site em 3 estágios (dependências → build → imagem final enxuta) |
| [`docker-compose.yml`](docker-compose.yml) | Liga os dois contêineres: portas, variáveis, volume de dados e ordem de inicialização |
| [`docker-compose.supabase.yml`](docker-compose.supabase.yml) | Complemento que troca o banco de demonstração pelo Supabase |

### 5. Publicar na internet (Vercel + Render)

O site vai para o **Vercel** e a API para o **Render**, que usa o mesmo `backend/Dockerfile`. Os dois publicam sozinhos a cada `git push`. O passo a passo está em [**DEPLOY.md**](DEPLOY.md), e a configuração do Render está em [`render.yaml`](render.yaml).

### Contas de demonstração

Senha de todas: `123456`.

| E-mail | Tipo | O que testar |
| --- | --- | --- |
| `usuario@setho.com` | Usuário | Doar, se voluntariar, favoritar. Tem o selo Apoiador SETHO |
| `ong@setho.com` | ONG | Painel, cadastros, inscritos e Assistente de IA. Tem o selo Apoiador SETHO |
| `patas@setho.com`, `viver@setho.com` | ONG | ONGs extras do catálogo |

## Configuração (`backend/.env`)

| Variável | Para quê | Obrigatória |
| --- | --- | --- |
| `DATABASE_URL` | Endereço do PostgreSQL (Supabase → Connect → Session pooler) | Sim |
| `JWT_SECRET_KEY` | Assina os tokens de login (texto longo e aleatório) | Sim |
| `CORS_ORIGINS` | Sites que podem chamar a API (em produção, o endereço do Vercel) | Em produção |
| `TRUST_PROXY` | `1` quando a API roda atrás de um proxy, como no Render | Em produção |
| `GEMINI_API_KEY` | Assistente de IA ([aistudio.google.com/apikey](https://aistudio.google.com/apikey)) | Para a IA |
| `EMAIL_PROVEDORES` | Ordem dos provedores de e-mail, ex.: `gmail,brevo` | Não |
| `GMAIL_USUARIO`, `GMAIL_SENHA_APP` | Envio pelo Gmail (senha de app, não a senha normal) | Para e-mail |
| `BREVO_API_KEY`, `BREVO_REMETENTE` | Envio pelo Brevo | Para e-mail |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_TEMPLATE` | Código de recuperação pelo WhatsApp (API oficial da Meta). Com modelo de autenticação aprovado, funciona a qualquer hora; sem modelo, manda texto a quem falou com o número nas últimas 24 h | Para WhatsApp |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`, `TWILIO_CONTENT_SID` | Código pelo WhatsApp via Twilio (bom para testes: Sandbox, sem Meta) | Para WhatsApp |
| `TWILIO_SMS_FROM` | Número da Twilio que envia o código por SMS (usa o mesmo SID e token) | Para SMS |
| `WHATSAPP_PROVEDORES` | Ordem de tentativa, ex.: `meta,twilio` (padrão) | Não |

Sem e-mail (ou sem WhatsApp) configurado, o código de recuperação de senha aparece no **terminal do backend**. O passo a passo de cada variável está em [`backend/.env.example`](backend/.env.example). O `.env` **nunca** vai para o GitHub.

## Testes

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest
```

São 243 testes, que rodam num banco temporário, sem tocar no Supabase, sem enviar e-mails e sem chamar a IA (essas partes são substituídas por *mocks*):

| Arquivo | O que verifica |
| --- | --- |
| `test_api.py` | Fluxos principais: doação, inscrição em vaga, notificações |
| `test_seguranca.py` | Isolamento entre ONGs, permissões, limites de login e de tamanho |
| `test_recuperacao.py` | Recuperação de senha, encerramento de sessões, provedores de e-mail |
| `test_validacao.py` | Regras de negócio dos cadastros da ONG |
| `test_endereco_contato.py` | Estado, CEP, WhatsApp e principais necessidades; privacidade do telefone |
| `test_ia_cadastro.py` | Ajuda da IA no cadastro: formato de cada campo, validação e limite de uso |
| `test_ia_perfil.py` | Ajuda da IA em Editar minha ONG: só ONG logada, contexto vindo do banco, limite por ONG |
| `test_apoiador.py` | Selo Apoiador SETHO |
| `test_pix.py` | Chave Pix da ONG: os 5 formatos do Banco Central, CPF/CNPJ com dígito verificador, cadastro e edição |
| `test_alcance_nacional.py` | Aviso de vaga nova só para quem é do mesmo estado da ONG |
| `test_documentos.py` | CPF (voluntário) e CNPJ (ONG): dígitos verificadores, documento único, CPF mascarado e sem troca depois |
| `test_selo_equipe.py` | Pedido do selo, área da equipe fechada para os outros, aprovar/recusar, dar/tirar o selo, comando `admin` |
| `test_recuperacao_whatsapp.py` | Código pelo WhatsApp da conta, mesma resposta exista ou não a conta, formato da Meta e da Twilio, ordem dos provedores, plano B no terminal |
| `test_recuperacao_sms.py` | Código por SMS, fixo recebe por e-mail, formato da Twilio, plano B, tela só mostra as formas configuradas |
| `test_exclusao_conta.py` | Excluir a conta: senha obrigatória, voluntário apagado, doações sem nome, ONG fora do catálogo e anonimizada, e-mail/CPF/CNPJ liberados |
| `test_vaga_encerrar_e_datas.py` | Encerrar e reabrir vaga (só a ONG dona), vaga encerrada sem inscrições, data de término obrigatória e não antes do início |
| `test_confirmacao_doacao.py` | Doação por Pix fica pendente até a ONG confirmar; só confirmadas somam na meta; só a ONG dona confirma |
| `test_config.py` | Configuração do banco |
| `test_producao.py` | CORS e IP real atrás do proxy (Render) |
| `test_nomes_senha.py` | Nomes sem números ou símbolos e regras de senha forte |

## Segurança

- Senhas e códigos de recuperação guardados só como **hash**.
- Login por **JWT**. Trocar ou redefinir a senha **encerra as sessões** nos outros aparelhos.
- **Permissões por tipo de conta**: só ONGs acessam o painel e a IA, e cada ONG vê apenas os próprios dados.
- **Limite de login**: 5 senhas erradas bloqueiam por 15 minutos.
- **Senhas fortes**: toda senha nova precisa ter 8 caracteres ou mais, com letras e números, e não pode ser uma senha comum (como `senha123`) nem igual ao e-mail.
- **Validação no backend**: e-mail, senha, nomes (sem números ou símbolos), CPF, CNPJ, estado, CEP, WhatsApp, metas, datas, vagas e tamanho máximo de 6 MB por pedido.
- **CPF protegido (LGPD)**: o número completo nunca sai da API; a pessoa vê só o final (`***.***.247-25`) e não pode trocá-lo depois do cadastro.
- **Exclusão de conta (LGPD)**: no Perfil. Conta de voluntário é apagada (as doações ficam sem identificar a pessoa); conta de ONG sai do catálogo e tem os dados anonimizados. A [Política de Privacidade](frontend/app/privacidade/page.tsx) fica em `/privacidade`.
- **Privacidade**: o WhatsApp de um usuário só aparece para as ONGs das vagas em que ele se inscreveu.
- Segredos no `.env`, fora do código e do GitHub.

## Estrutura de pastas

```
setho_project/
├── backend/
│   ├── app.py               # cria o app Flask, registra rotas e os comandos "apoiador" e "admin"
│   ├── config.py            # lê e valida o .env
│   ├── models.py            # tabelas do banco (SQLAlchemy)
│   ├── authz.py             # token JWT e permissões
│   ├── validacao.py         # regras de negócio (metas, datas, estado, CEP, WhatsApp)
│   ├── limite_login.py      # bloqueio após tentativas erradas
│   ├── ia_service.py        # integração com o Gemini
│   ├── email_service.py     # envio de e-mail (Gmail e Brevo)
│   ├── whatsapp_service.py  # envio do código de recuperação pelo WhatsApp (Meta e Twilio)
│   ├── sms_service.py       # envio do código de recuperação por SMS (Twilio)
│   ├── exclusao.py          # exclusão de conta: apaga (voluntário) ou anonimiza (ONG)
│   ├── twilio_api.py        # conversa com a API de mensagens da Twilio (SMS e WhatsApp)
│   ├── seed.py              # dados de demonstração
│   ├── routes/              # rotas da API, uma área por arquivo
│   ├── migrations/          # versões da estrutura do banco
│   └── tests/               # testes automatizados
└── frontend/
    └── app/
        ├── page.tsx         # telas e navegação
        ├── services/        # api.ts (chamadas HTTP) e repository.ts (ações)
        ├── components/      # layout, assistente de IA (painel e cadastro), recuperação de senha
        ├── models/          # tipos TypeScript dos dados
        └── utils/           # formatação, estados do Brasil, CEP e WhatsApp
```

## Limitações e próximos passos

- O Pix vai direto para a ONG e a **confirmação é manual**: a ONG confere o extrato e confirma cada doação no painel. Próximo passo: integrar um meio de pagamento com aviso automático (webhook), para confirmar sem depender da ONG.
- O selo Apoiador SETHO é **conferido pela equipe** na Área da equipe SETHO (o SETHO não consulta o Apoia.se): próximo passo, aprovar automaticamente pela API do Apoia.se. Para colocar uma conta na equipe: `flask --app app admin <email>` (uma vez, com o `.env` apontando para o banco).
- O bloqueio de login fica na memória do servidor: em produção, guardar em Redis ou no banco.
- Publicar o sistema na internet (hospedagem do frontend e do backend).

## Equipe

<!-- Preencham com os nomes e o papel de cada integrante. -->
- 
