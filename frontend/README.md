# SETHO · Frontend

Telas do SETHO em Next.js + React + TypeScript. Todos os dados vêm da API Flask da pasta [`backend/`](../backend/).

A documentação completa (o que é o projeto, arquitetura, IA e como rodar) está no [README principal](../README.md).

## Rodar

Com o backend já rodando na porta 5000:

```powershell
npm ci        # só na primeira vez
npm run dev   # abre em http://localhost:5173
```

O endereço da API fica em `.env.local` (`NEXT_PUBLIC_API_URL=http://127.0.0.1:5000`). Há um modelo em `.env.example`.

## Organização

| Arquivo ou pasta | O que tem |
| --- | --- |
| `app/page.tsx` | Telas e navegação por endereço (`#/ongs`, `#/painel`…) |
| `app/servicos/api.ts` | Único lugar que faz chamadas HTTP; envia o token de login |
| `app/servicos/repository.ts` | Ações da tela (doar, inscrever-se, salvar) traduzidas em chamadas à API |
| `app/componentes/` | Layout, Assistente de IA, recuperação de senha, elementos comuns |
| `app/modelos/setho.ts` | Tipos TypeScript dos dados |
| `app/forms.tsx`, `app/user-ui.tsx` | Formulários e componentes visuais reutilizáveis |
| `app/globals.css`, `app/user-theme.css` | Identidade visual |
| `components/ui/` | Componentes prontos do shadcn/ui |

## Comandos

| Comando | Para quê |
| --- | --- |
| `npm run dev` | Servidor de desenvolvimento |
| `npm run build` | Versão de produção (também checa os tipos) |
| `npm run start` | Roda a versão de produção |
| `npm run lint` | Verificador de estilo de código |
