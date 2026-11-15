import path from "node:path";
import { fileURLToPath } from "node:url";

// Pasta do frontend. Fixar a raiz evita que o Next.js "suba" para pastas acima
// (ex.: Documents) quando encontra outro package-lock.json por lá, o que fazia
// o tailwindcss não ser encontrado e o servidor de desenvolvimento estourar a memória.
const frontendRoot = path.dirname(fileURLToPath(import.meta.url));

const nextConfig = {
  // Build "standalone": junta em .next/standalone só o necessário para rodar
  // o site (usado pela imagem Docker). Não muda nada no "npm run dev".
  output: "standalone" as const,
  turbopack: {
    root: frontendRoot,
  },
  outputFileTracingRoot: frontendRoot,
};

export default nextConfig;
