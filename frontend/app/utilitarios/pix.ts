/** Pix "copia e cola" (BR Code) gerado a partir da chave Pix da ONG. */

/** Um campo EMV: ID de 2 dígitos + tamanho com 2 dígitos + valor. */
function campo(id: string, valor: string) {
  return id + String(valor.length).padStart(2, "0") + valor;
}

function textoSimples(texto: string, maximo: number) {
  return texto
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^A-Za-z0-9 ]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toUpperCase()
    .slice(0, maximo)
    .trim();
}

/** CRC16-CCITT (polinômio 0x1021, valor inicial 0xFFFF), exigido pelo Pix. */
export function crc16(texto: string) {
  let crc = 0xffff;
  for (let i = 0; i < texto.length; i++) {
    crc ^= texto.charCodeAt(i) << 8;
    for (let bit = 0; bit < 8; bit++) {
      crc = crc & 0x8000 ? ((crc << 1) ^ 0x1021) & 0xffff : (crc << 1) & 0xffff;
    }
  }
  return crc.toString(16).toUpperCase().padStart(4, "0");
}

export type PixCobranca = {
  /** Chave Pix já padronizada pelo backend. */
  chave: string;
  /** Nome de quem recebe (a ONG). */
  nome: string;
  /** Cidade de quem recebe. */
  cidade: string;
  /** Valor em reais. */
  valor: number;
  /** Identificador da doação (até 25 letras e números). */
  identificador?: string;
};

/** Monta o texto do Pix "copia e cola", que também vira o QR Code. */
export function pixCopiaECola({
  chave,
  nome,
  cidade,
  valor,
  identificador,
}: PixCobranca) {
  const txid =
    (identificador || "").replace(/[^A-Za-z0-9]/g, "").slice(0, 25) || "***";
  const semCrc =
    campo("00", "01") +
    campo("26", campo("00", "br.gov.bcb.pix") + campo("01", chave)) +
    campo("52", "0000") +
    campo("53", "986") +
    campo("54", valor.toFixed(2)) +
    campo("58", "BR") +
    campo("59", textoSimples(nome, 25) || "ONG") +
    campo("60", textoSimples(cidade, 15) || "BRASIL") +
    campo("62", campo("05", txid)) +
    "6304";
  return semCrc + crc16(semCrc);
}

/** Tipo da chave, para mostrar na tela ("Chave Pix: CNPJ"). */
export function tipoDaChavePix(chave: string) {
  if (chave.includes("@")) return "e-mail";
  if (chave.startsWith("+")) return "celular";
  if (/^\d{11}$/.test(chave)) return "CPF";
  if (/^\d{14}$/.test(chave)) return "CNPJ";
  return "chave aleatória";
}

/** Confere a chave antes de enviar o cadastro (o backend confere de novo). */
export function erroNaChavePix(valor: string) {
  const texto = valor.trim();
  if (!texto) return "";
  if (texto.includes("@"))
    return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(texto)
      ? ""
      : "A chave Pix de e-mail parece incompleta. Confira o endereço.";
  if (/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(texto))
    return "";
  const numeros = texto.replace(/\D/g, "");
  if (texto.startsWith("+") || texto.includes("(")) {
    const local = numeros.startsWith("55") ? numeros.slice(2) : numeros;
    return [10, 11].includes(local.length)
      ? ""
      : "A chave Pix de celular precisa ter DDD, por exemplo +55 83 99999-0000.";
  }
  if (!/[a-z]/i.test(texto) && [11, 14].includes(numeros.length)) return "";
  return "Chave Pix não reconhecida. Use CPF, CNPJ, e-mail, celular com +55 ou a chave aleatória.";
}
