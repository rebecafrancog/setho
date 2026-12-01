/**
 * Utilidades brasileiras: estados, máscaras de CEP e telefone, link do
 * WhatsApp e consulta de CEP no ViaCEP (https://viacep.com.br).
 *
 * O banco guarda CEP e telefone só com números; estas funções formatam
 * para mostrar na tela.
 */

export const ESTADOS: { sigla: string; nome: string }[] = [
  { sigla: "AC", nome: "Acre" },
  { sigla: "AL", nome: "Alagoas" },
  { sigla: "AP", nome: "Amapá" },
  { sigla: "AM", nome: "Amazonas" },
  { sigla: "BA", nome: "Bahia" },
  { sigla: "CE", nome: "Ceará" },
  { sigla: "DF", nome: "Distrito Federal" },
  { sigla: "ES", nome: "Espírito Santo" },
  { sigla: "GO", nome: "Goiás" },
  { sigla: "MA", nome: "Maranhão" },
  { sigla: "MT", nome: "Mato Grosso" },
  { sigla: "MS", nome: "Mato Grosso do Sul" },
  { sigla: "MG", nome: "Minas Gerais" },
  { sigla: "PA", nome: "Pará" },
  { sigla: "PB", nome: "Paraíba" },
  { sigla: "PR", nome: "Paraná" },
  { sigla: "PE", nome: "Pernambuco" },
  { sigla: "PI", nome: "Piauí" },
  { sigla: "RJ", nome: "Rio de Janeiro" },
  { sigla: "RN", nome: "Rio Grande do Norte" },
  { sigla: "RS", nome: "Rio Grande do Sul" },
  { sigla: "RO", nome: "Rondônia" },
  { sigla: "RR", nome: "Roraima" },
  { sigla: "SC", nome: "Santa Catarina" },
  { sigla: "SP", nome: "São Paulo" },
  { sigla: "SE", nome: "Sergipe" },
  { sigla: "TO", nome: "Tocantins" },
];

export const soDigitos = (valor: unknown) =>
  String(valor ?? "").replace(/\D/g, "");

/** "58055000" → "58055-000" (aceita o valor sendo digitado). */
export function formatarCep(valor: unknown) {
  const d = soDigitos(valor).slice(0, 8);
  return d.length > 5 ? `${d.slice(0, 5)}-${d.slice(5)}` : d;
}

/** "52998224725" → "529.982.247-25" (vai formatando enquanto a pessoa digita). */
export function formatarCpf(valor: unknown) {
  const d = soDigitos(valor).slice(0, 11);
  return d
    .replace(/^(\d{3})(\d)/, "$1.$2")
    .replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d{1,2})$/, ".$1-$2");
}

/** "11222333000181" → "11.222.333/0001-81". */
export function formatarCnpj(valor: unknown) {
  const d = soDigitos(valor).slice(0, 14);
  return d
    .replace(/^(\d{2})(\d)/, "$1.$2")
    .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d)/, ".$1/$2")
    .replace(/(\d{4})(\d{1,2})$/, "$1-$2");
}

/**
 * Confere os dígitos verificadores do CPF (os 2 últimos números), com a mesma
 * conta que o backend faz em validacao.py. CPFs com todos os números iguais
 * (111.111.111-11) passam na conta, mas não existem: também são recusados.
 */
export function cpfValido(valor: unknown) {
  const d = soDigitos(valor);
  if (d.length !== 11 || /^(\d)\1+$/.test(d)) return false;
  for (const tamanho of [9, 10]) {
    let soma = 0;
    for (let i = 0; i < tamanho; i++) soma += Number(d[i]) * (tamanho + 1 - i);
    if (((soma * 10) % 11) % 10 !== Number(d[tamanho])) return false;
  }
  return true;
}

/** Confere os dígitos verificadores do CNPJ (mesma conta do backend). */
export function cnpjValido(valor: unknown) {
  const d = soDigitos(valor);
  if (d.length !== 14 || /^(\d)\1+$/.test(d)) return false;
  const pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
  for (const [tamanho, usados] of [
    [12, pesos],
    [13, [6, ...pesos]],
  ] as const) {
    let soma = 0;
    for (let i = 0; i < tamanho; i++) soma += Number(d[i]) * usados[i];
    const resto = soma % 11;
    if ((resto < 2 ? 0 : 11 - resto) !== Number(d[tamanho])) return false;
  }
  return true;
}

/** "83999990001" → "(83) 99999-0001"; fixo com 10 números → "(83) 3222-1111". */
export function formatarTelefone(valor: unknown) {
  const d = soDigitos(valor).slice(0, 11);
  if (d.length <= 2) return d.length ? `(${d}` : "";
  const ddd = `(${d.slice(0, 2)}) `,
    resto = d.slice(2);
  const meio = d.length === 11 ? 5 : 4;
  return resto.length > meio
    ? `${ddd}${resto.slice(0, meio)}-${resto.slice(meio)}`
    : ddd + resto;
}

/** Link que abre a conversa no WhatsApp (com o código do Brasil, 55). */
export function linkWhatsApp(telefone: unknown, mensagem?: string) {
  const d = soDigitos(telefone);
  if (d.length < 10) return null;
  const texto = mensagem ? `?text=${encodeURIComponent(mensagem)}` : "";
  return `https://wa.me/55${d}${texto}`;
}

/**
 * Cidades de um estado, na API pública do IBGE
 * (https://servicodados.ibge.gov.br/api/docs/localidades).
 * Guarda a resposta de cada estado em memória: trocar de estado e voltar
 * não chama a API de novo.
 */
const cidadesPorUf = new Map<string, Promise<string[]>>();

export function buscarCidades(uf: string): Promise<string[]> {
  if (!cidadesPorUf.has(uf)) {
    const pedido = fetch(
      `https://servicodados.ibge.gov.br/api/v1/localidades/estados/${uf}/municipios`,
    )
      .then((resposta) => {
        if (!resposta.ok) throw new Error("IBGE indisponível");
        return resposta.json();
      })
      .then((municipios: { nome: string }[]) => municipios.map((m) => m.nome));
    // Se der erro, esquece o pedido para tentar de novo na próxima vez.
    pedido.catch(() => cidadesPorUf.delete(uf));
    cidadesPorUf.set(uf, pedido);
  }
  return cidadesPorUf.get(uf)!;
}

export type EnderecoCep = {
  state: string;
  city: string;
  district: string;
  address: string;
};

/**
 * Consulta o CEP no ViaCEP. Devolve null se o CEP não existir.
 * Lança erro se o serviço estiver fora do ar (a tela pede para preencher à mão).
 */
export async function buscarCep(cep: string): Promise<EnderecoCep | null> {
  const d = soDigitos(cep);
  if (d.length !== 8) return null;
  const resposta = await fetch(`https://viacep.com.br/ws/${d}/json/`);
  if (!resposta.ok) throw new Error("ViaCEP indisponível");
  const dados = await resposta.json();
  if (dados.erro) return null; // o ViaCEP responde {erro: true} para CEP inexistente
  return {
    state: dados.uf,
    city: dados.localidade,
    district: dados.bairro || "",
    address: dados.logradouro || "",
  };
}
