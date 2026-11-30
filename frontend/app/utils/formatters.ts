/** Funções puras de apresentação, sem dependência da interface. */
export const money = (value: number) =>
  value.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

export const date = (value: string) =>
  Number.isFinite(Date.parse(value))
    ? new Date(value + "T12:00:00").toLocaleDateString("pt-BR")
    : "Prazo não informado";

/** Teto por doação (o mesmo da API, em backend/routes/doacao_routes.py). */
export const DOACAO_MAXIMA = 100000;

export function textoDeValor(texto: string) {
  const limpo = texto.replace(/\./g, ",").replace(/[^\d,]/g, "");
  const [inteiro = "", ...resto] = limpo.split(",");
  const reais = inteiro.replace(/^0+(?=\d)/, "").slice(0, 6);
  return limpo.includes(",")
    ? `${reais || "0"},${resto.join("").slice(0, 2)}`
    : reais;
}

/** "12,50" → 12.5 (texto vazio ou inválido → 0). */
export const valorDoTexto = (texto: string) =>
  Number(texto.replace(",", ".")) || 0;
