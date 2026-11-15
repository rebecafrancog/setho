# Publicar o SETHO na internet (Vercel + Render)

O SETHO fica no ar em três serviços, todos com plano gratuito:

| Parte | Onde | Endereço de exemplo |
| --- | --- | --- |
| Site (frontend Next.js) | [Vercel](https://vercel.com) | `https://setho.vercel.app` |
| API (backend Flask) | [Render](https://render.com) | `https://setho-api.onrender.com` |
| Banco de dados | [Supabase](https://supabase.com) | (já existe) |

```
Navegador ──► Vercel (site) ──► Render (API) ──► Supabase (banco)
                                     └──► Gemini (IA) · Brevo/Gmail (e-mail)
```

Os dois serviços publicam **sozinhos a cada `git push`** no branch `main`.

---

## Antes de começar

- [ ] O código está no GitHub, no branch `main`.
- [ ] O banco do Supabase está com as migrações aplicadas (`flask --app app db upgrade`).
- [ ] Você tem em mãos: a `DATABASE_URL` do Supabase (botão **Connect** → **Session pooler**) e a `GEMINI_API_KEY`.

## 1. API no Render

1. Crie uma conta em https://render.com entrando **com o GitHub**.
2. No painel, clique em **New** → **Blueprint** e escolha o repositório `setho_projeto`.
3. O Render lê o arquivo [`render.yaml`](render.yaml) e mostra o serviço **setho-api**. Ele pede os valores marcados como segredo:

   | Variável | Valor |
   | --- | --- |
   | `DATABASE_URL` | A URI do Supabase (Session pooler), com a senha |
   | `CORS_ORIGINS` | **Deixe em branco por enquanto** (você preenche no passo 3) |
   | `GEMINI_API_KEY` | A chave da IA |
   | `BREVO_*`, `GMAIL_*` | Opcionais (e-mail de recuperação de senha) |

   O `JWT_SECRET_KEY` é gerado pelo próprio Render.
4. Clique em **Apply**. O primeiro deploy leva alguns minutos: o Render monta a imagem com o mesmo `backend/Dockerfile` do Docker local.
5. Quando aparecer **Live**, copie o endereço do serviço (ex.: `https://setho-api.onrender.com`) e teste no navegador:
   `https://setho-api.onrender.com/health` → deve mostrar `"status":"ok"`.

## 2. Site no Vercel

1. Crie uma conta em https://vercel.com entrando **com o GitHub**.
2. Clique em **Add New** → **Project** e importe o repositório `setho_projeto`.
3. Antes de publicar, ajuste:
   - **Root Directory**: clique em **Edit** e escolha **`frontend`**. Essa configuração é a mais importante: o site está nessa pasta.
   - **Environment Variables**: acrescente
     `NEXT_PUBLIC_API_URL` = o endereço do Render, **sem barra no final** (ex.: `https://setho-api.onrender.com`).
4. Clique em **Deploy**. Quando terminar, copie o endereço do site (ex.: `https://setho.vercel.app`).

## 3. Ligar um ao outro (CORS)

A API só aceita pedidos de sites autorizados. Volte ao Render:

1. **setho-api** → **Environment** → `CORS_ORIGINS` = o endereço do Vercel, **sem barra no final** (ex.: `https://setho.vercel.app`).
2. Salve. O Render reinicia a API sozinho.

Pronto: abra o endereço do Vercel e entre com uma conta.

---

## Depois de publicado

- **Atualizar:** faça `git push` no `main`. O Vercel publica o site e o Render publica a API (só quando algo em `backend/` mudar).
- **Mudou o `NEXT_PUBLIC_API_URL`?** Ele entra no código na hora do build: no Vercel, vá em **Deployments** → **Redeploy**.
- **Mais de um endereço autorizado:** separe por vírgula no `CORS_ORIGINS`, por exemplo `https://setho.vercel.app,http://localhost:5173`.
- **Logs da API:** Render → setho-api → **Logs**. Sem e-mail configurado, o código de recuperação de senha aparece ali.

## Limitações do plano gratuito

- **A API "dorme"** depois de cerca de 15 minutos sem uso, e o primeiro acesso depois disso demora perto de 1 minuto. **No dia da banca, abram o site alguns minutos antes.**
- **E-mail:** alguns provedores de nuvem bloqueiam o SMTP (que o Gmail usa). Por isso o `render.yaml` tenta o **Brevo** primeiro, porque ele envia pela internet comum (HTTPS).
- **Endereços de prévia do Vercel** (os que ele cria para cada branch) não estão no `CORS_ORIGINS`, então não conseguem chamar a API. Use o endereço principal.

## Problemas comuns

| Sintoma | Causa provável | Solução |
| --- | --- | --- |
| "Não foi possível conectar ao servidor" | API dormindo, ou `NEXT_PUBLIC_API_URL` errado | Aguarde 1 minuto e recarregue; confira a variável no Vercel e faça Redeploy |
| Erro de CORS no console do navegador (F12) | `CORS_ORIGINS` diferente do endereço do site | Copie o endereço exato do Vercel, sem barra final |
| Deploy do Render falha no `/health` | `DATABASE_URL` errada | Confira a URI do Session pooler e a senha |
| Vercel não encontra o Next.js | Root Directory errado | Settings → General → Root Directory = `frontend` |
