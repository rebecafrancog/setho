/** Funções puras de apresentação, sem dependência da interface. */
export const money = (value: number) =>
  value.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

export const date = (value: string) =>
  Number.isFinite(Date.parse(value))
    ? new Date(value + "T12:00:00").toLocaleDateString("pt-BR")
    : "Prazo não informado";

/** Teto por doação (o mesmo da API, em backend/routes/doacao_routes.py). */
export const DOACAO_MAXIMA = 100000;

/**
 * Campo de dinheiro com a vírgula automática (como nos apps de banco): a pessoa
 * digita só números e eles preenchem os centavos da direita para a esquerda.
 * "2" → "0,02", "250" → "2,50", "150000" → "1.500,00". Letras e sinais somem.
 */
export function mascaraReais(texto: string, maxDigitos = 8) {
  const digitos = texto.replace(/\D/g, "").replace(/^0+/, "").slice(0, maxDigitos);
  if (!digitos) return "";
  const centavos = digitos.padStart(3, "0");
  const reais = centavos.slice(0, -2).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${reais},${centavos.slice(-2)}`;
}

/** Número em reais → texto da máscara: 2500.75 → "2.500,75". */
export const reaisParaMascara = (valor: number | string, maxDigitos = 8) =>
  mascaraReais(String(Math.round(Number(valor) * 100)), maxDigitos);

/** "12,50" → 12.5 (texto vazio ou inválido → 0). */
export const valorDoTexto = (texto: string) =>
  Number(texto.replace(/\./g, "").replace(",", ".")) || 0;
