/**
 * Validação dos formulários, ANTES de enviar para a API.
 *
 * Mesmas regras do backend (backend/validacao.py). Aqui é só para avisar a
 * pessoa na hora; quem garante a regra é o backend, porque qualquer um pode
 * chamar a API sem passar por esta tela.
 *
 * Cada função devolve a mensagem de erro, ou '' quando o valor está certo.
 */

const SENHA_MINIMA = 8;
const SENHAS_COMUNS = new Set([
  '12345678', '123456789', '1234567890', '87654321', '12341234', '11111111',
  '00000000', 'senha123', 'senha1234', 'senha12345', 'mudar123', 'password1',
  'password123', 'qwerty123', 'abc12345', 'abcd1234', 'a1234567', 'admin123',
  'brasil123', 'iloveyou1', 'setho123', 'setho1234',
]);

export const REQUISITOS_SENHA = `Mínimo de ${SENHA_MINIMA} caracteres, com letras e números.`;

const limpar = (valor: unknown) => String(valor ?? '').trim().split(/\s+/).join(' ');
const letras = (texto: string) => (texto.match(/\p{L}/gu) || []).length;

/** Só letras, com espaço, ' - ou . entre elas ("D'Ávila", "Ana-Clara"). */
function soLetras(valor: unknown, campo: string) {
  const texto = limpar(valor);
  if (/[^\p{L} '\-.]/u.test(texto)) return `${campo} deve ter apenas letras, sem números ou símbolos.`;
  if (letras(texto) < 2 || texto.length > 120) return `${campo} precisa ter entre 2 e 120 letras.`;
  return '';
}

// Recebem só o valor: o formulário chama check(valor, todosOsValores), e o
// segundo argumento não pode virar o nome do campo na mensagem.
export const validarNome = (valor: unknown) => soLetras(valor, 'O nome');
export const validarCidade = (valor: unknown) => soLetras(valor, 'A cidade');

/** Nome da ONG: pode ter números ("Associação 13 de Maio"), mas precisa de letras. */
export function validarNomeOng(valor: unknown) {
  const texto = limpar(valor);
  if (letras(texto) < 2 || texto.length > 150) return 'O nome da ONG precisa ter pelo menos 2 letras.';
  return '';
}

/** Senha nova: 8+ caracteres, letras e números, fora da lista de comuns, diferente do e-mail. */
export function validarSenha(valor: unknown, email?: unknown) {
  const senha = String(valor ?? '');
  if (senha.length < SENHA_MINIMA) return `A senha precisa ter pelo menos ${SENHA_MINIMA} caracteres.`;
  if (senha.length > 128) return 'A senha pode ter no máximo 128 caracteres.';
  if (!/\p{L}/u.test(senha) || !/\d/.test(senha)) return 'A senha precisa ter letras e números.';
  const emailTexto = String(email ?? '').toLowerCase();
  const usuarioEmail = emailTexto.split('@')[0];
  const minuscula = senha.toLowerCase();
  if (SENHAS_COMUNS.has(minuscula) || (usuarioEmail && (minuscula === usuarioEmail || minuscula === emailTexto))) {
    return 'Essa senha é muito fácil de adivinhar. Escolha outra.';
  }
  return '';
}
