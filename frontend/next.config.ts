import path from "node:path";
import { fileURLToPath } from "node:url";
import type { NextConfig } from "next";

// Pasta do frontend. Fixar a raiz evita que o Next.js "suba" para pastas acima
// (ex.: Documents) quando encontra outro package-lock.json por lá, o que fazia
// o tailwindcss não ser encontrado e o servidor de desenvolvimento estourar a memória.
const frontendRoot = path.dirname(fileURLToPath(import.meta.url));

// A Vercel define VERCEL=1 durante o build. Lá, ela mesma organiza os arquivos
// publicados: o build "standalone" e a raiz fixa acima fazem a publicação
// procurar o resultado do build na pasta errada (erro ENOENT em
// routes-manifest-deterministic.json). Por isso esses ajustes valem só fora
// da Vercel: no computador e na imagem Docker.
const naVercel = process.env.VERCEL === "1";

const nextConfig: NextConfig = naVercel
  ? {}
  : {
      // Build "standalone": junta em .next/standalone só o necessário para rodar
      // o site (usado pela imagem Docker). Não muda nada no "npm run dev".
      output: "standalone",
      turbopack: {
        root: frontendRoot,
      },
      outputFileTracingRoot: frontendRoot,
    };

export default nextConfig;
