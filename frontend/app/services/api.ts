/**
 * Cliente HTTP do SETHO.
 *
 * Toda chamada passa por aqui para: (1) apontar para o Flask,
 * (2) enviar o JWT e (3) transformar erro da API em Error().
 * A tela não precisa saber a URL nem o header Authorization.
 */

const TOKEN_KEY = 'setho-token';
const TOKEN_SESSION_KEY = 'setho-token-session';

export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:5000';

export function getToken() {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_SESSION_KEY);
}

export function setToken(token: string, remember = true) {
  clearToken();
  if (remember) localStorage.setItem(TOKEN_KEY, token);
  else sessionStorage.setItem(TOKEN_SESSION_KEY, token);
}

/** Troca o token salvo mantendo onde ele estava ("lembrar de mim" ou só esta sessão). */
export function replaceToken(token: string) {
  setToken(token, localStorage.getItem(TOKEN_KEY) !== null);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(TOKEN_SESSION_KEY);
}

export async function api<T = unknown>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }
  const token = getToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {...options, headers});
  } catch {
    throw new Error('Não foi possível conectar ao servidor. Confira se o Flask está rodando.');
  }

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || payload.msg || 'Não foi possível concluir esta ação.');
  }
  return payload as T;
}

export const sid = (value: unknown) => (value == null ? '' : String(value));
