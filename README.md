# SETHO · juntos por um futuro melhor

Plataforma web que conecta **ONGs** a **doadores e voluntários**. As ONGs publicam necessidades, projetos e vagas de voluntariado. As pessoas encontram causas perto delas, doam e se inscrevem para ajudar. Um **Assistente de Escrita com IA** ajuda as ONGs a divulgar o próprio trabalho.

Projeto Integrador · Análise e Desenvolvimento de Sistemas.

---

## O problema

ONGs pequenas fazem um trabalho importante, mas têm pouca visibilidade. Elas não têm site próprio, equipe de comunicação nem verba de marketing. Do outro lado, muita gente quer ajudar e não sabe por onde começar, nem em quem confiar.

O SETHO reúne os dois lados num só lugar e dá às ONGs uma ferramenta de IA para escrever divulgações claras e atrativas.

## Funcionalidades

**Para quem quer ajudar (conta de usuário)**
- Buscar ONGs por cidade, bairro e causa, e favoritar as preferidas.
- Ver necessidades e projetos com meta e barra de progresso, e doar (Pix **demonstrativo**, sem cobrança real).
- Encontrar vagas de voluntariado e se inscrever.
- Acompanhar as próprias doações, voluntariados e notificações.

**Para ONGs (conta de ONG)**
- Cadastro da ONG em 4 etapas e edição do perfil (logo, capa, missão, história).
- Publicar e editar necessidades, projetos e vagas.
- Ver doações recebidas e voluntários inscritos, e atualizar o status de cada inscrição.
- **Assistente de Escrita com IA:** cria posts para Instagram, WhatsApp ou site, revisa textos e reescreve descrições.

**Para todos**
- Cadastro, login, edição de perfil e troca de senha.
- **Recuperação de senha** por código enviado por e-mail.
- Selo **Apoiador SETHO** para quem apoia a manutenção da plataforma ([apoia.se/setho](https://apoia.se/setho)).
- Layout responsivo para celular e computador.

## Arquitetura

```mermaid
flowchart LR
    U[Navegador] --> F["Frontend<br/>Next.js + React<br/>porta 5173"]
    F -- "HTTP + JSON<br/>token JWT" --> B["Backend (API)<br/>Python + Flask<br/>porta 5000"]
    B -- SQLAlchemy --> D[("PostgreSQL<br/>Supabase")]
    B -- google-genai --> G["IA: Gemini<br/>(Google)"]
    B -- "SMTP / API" --> E["E-mail<br/>Gmail · Brevo"]
```

O frontend **só conversa com o backend**. É o backend que acessa o banco, a IA e o envio de e-mail. Assim as senhas e chaves ficam apenas no servidor, nunca no navegador.

| Camada | Tecnologias | Pasta |
| --- | --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui | [`frontend/`](frontend/) |
| Backend | Python, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-JWT-Extended | [`backend/`](backend/) |
| Banco de dados | PostgreSQL no Supabase (SQLite em memória nos testes e na demonstração) | [`backend/migrations/`](backend/migrations/) |
| IA | Gemini (`gemini-3.5-flash-lite`) via SDK `google-genai` | [`backend/ia_service.py`](backend/ia_service.py) |
| E-mail | Gmail (SMTP) e Brevo (API) | [`backend/email_service.py`](backend/email_service.py) |
| Testes | pytest (60 testes) | [`backend/tests/`](backend/tests/) |

## Inteligência Artificial

| Pergunta | Resposta |
| --- | --- |
| Qual recurso? | Um modelo de linguagem (LLM): Gemini, do Google |
| Qual problema? | ONGs pequenas não têm quem escreva sua comunicação; textos com erros ou pouco atrativos atraem menos doadores e voluntários |
| O que a IA faz? | **Divulgar** (cria post para Instagram, WhatsApp ou site), **revisar** (corrige e explica cada correção) e **melhorar** (reescreve com mais clareza) |
| Como é integrada? | Rota `POST /api/ong/ia/escrever` no Flask → `ia_service.py` monta o pedido e chama o Gemini → a resposta volta para a tela do assistente |
| Resultado | Texto pronto para copiar, lista de alterações (antes, depois e motivo) e até 3 dicas de divulgação |

Técnicas usadas:
1. **Prompt de sistema** com regras fixas: não inventar números, datas ou depoimentos; português do Brasil; tratar as pessoas atendidas com dignidade.
2. **Contexto com dados reais**: nome, cidade, causa e missão da ONG vêm do banco, então o texto sai personalizado e verdadeiro.
3. **Saída estruturada**: a IA é obrigada a responder num formato JSON fixo (`texto`, `alteracoes`, `dicas`).
4. **Proteções**: limite de 4.000 caracteres, mensagens amigáveis para falhas e chave da IA guardada só no servidor.

## Como rodar

**Pré-requisitos:** Python 3.11 ou mais novo, e Node.js 22.13 ou mais novo.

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
| `GEMINI_API_KEY` | Assistente de IA ([aistudio.google.com/apikey](https://aistudio.google.com/apikey)) | Para a IA |
| `EMAIL_PROVEDORES` | Ordem dos provedores de e-mail, ex.: `gmail,brevo` | Não |
| `GMAIL_USUARIO`, `GMAIL_SENHA_APP` | Envio pelo Gmail (senha de app, não a senha normal) | Para e-mail |
| `BREVO_API_KEY`, `BREVO_REMETENTE` | Envio pelo Brevo | Para e-mail |

Sem e-mail configurado, o código de recuperação de senha aparece no **terminal do backend**. O passo a passo de cada variável está em [`backend/.env.example`](backend/.env.example). O `.env` **nunca** vai para o GitHub.

## Testes

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest
```

São 60 testes, que rodam num banco temporário, sem tocar no Supabase e sem enviar e-mails:

| Arquivo | O que verifica |
| --- | --- |
| `test_api.py` | Fluxos principais: doação, inscrição em vaga, notificações |
| `test_seguranca.py` | Isolamento entre ONGs, permissões, limites de login e de tamanho |
| `test_recuperacao.py` | Recuperação de senha, encerramento de sessões, provedores de e-mail |
| `test_validacao.py` | Regras de negócio dos cadastros da ONG |
| `test_apoiador.py` | Selo Apoiador SETHO |
| `test_config.py` | Configuração do banco |

## Segurança

- Senhas e códigos de recuperação guardados só como **hash**.
- Login por **JWT**. Trocar ou redefinir a senha **encerra as sessões** nos outros aparelhos.
- **Permissões por tipo de conta**: só ONGs acessam o painel e a IA, e cada ONG vê apenas os próprios dados.
- **Limite de login**: 5 senhas erradas bloqueiam por 15 minutos.
- **Validação no backend**: e-mail, senha, metas, datas, vagas e tamanho máximo de 6 MB por pedido.
- Segredos no `.env`, fora do código e do GitHub.

## Estrutura de pastas

```
setho_project/
├── backend/
│   ├── app.py               # cria o app Flask, registra rotas e o comando "apoiador"
│   ├── config.py            # lê e valida o .env
│   ├── models.py            # tabelas do banco (SQLAlchemy)
│   ├── authz.py             # token JWT e permissões
│   ├── validacao.py         # regras de negócio
│   ├── limite_login.py      # bloqueio após tentativas erradas
│   ├── ia_service.py        # integração com o Gemini
│   ├── email_service.py     # envio de e-mail (Gmail e Brevo)
│   ├── seed.py              # dados de demonstração
│   ├── routes/              # rotas da API, uma área por arquivo
│   ├── migrations/          # versões da estrutura do banco
│   └── tests/               # testes automatizados
└── frontend/
    └── app/
        ├── page.tsx         # telas e navegação
        ├── services/        # api.ts (chamadas HTTP) e repository.ts (ações)
        ├── components/      # layout, assistente de IA, recuperação de senha
        └── models/          # tipos TypeScript dos dados
```

## Limitações e próximos passos

- O **pagamento é demonstrativo**: integrar um meio de pagamento real (Pix com confirmação automática).
- O selo Apoiador SETHO é dado **manualmente** pela equipe (`flask --app app apoiador <email>`): integrar com a API do Apoia.se.
- O bloqueio de login fica na memória do servidor: em produção, guardar em Redis ou no banco.
- Tipagem do frontend: trocar os `any` por tipos específicos.
- Publicar o sistema na internet (hospedagem do frontend e do backend).

## Equipe

<!-- Preencham com os nomes e o papel de cada integrante. -->
- 
