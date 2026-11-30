"""Login com conta Google ("Entrar com Google").

Como funciona:
1. No site, o botão do Google (Google Identity Services) devolve uma
   "credencial": um token JWT assinado pelo Google com nome e e-mail da pessoa.
2. O site manda essa credencial para a API (/auth/google ou /auth/register).
3. Aqui conferimos, com a biblioteca oficial do Google, a assinatura, a
   validade e se o token foi emitido para o SETHO (o nosso GOOGLE_CLIENT_ID).
   Só depois disso confiamos no e-mail que vem dentro dele.

A senha da conta Google nunca passa pelo SETHO. O GOOGLE_CLIENT_ID não é
segredo (aparece no próprio site); sem ele, o login com Google fica desligado.
"""

import os

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from validacao import DadoInvalido

# Reaproveitado entre os pedidos: baixa as chaves públicas do Google.
_transporte = google_requests.Request()

TAMANHO_MAXIMO = 4096  # uma credencial real tem bem menos que isso


class CredencialGoogleInvalida(DadoInvalido):
    """Vira resposta 400 com a mensagem (errorhandler de DadoInvalido no app.py)."""


def client_id() -> str:
    return (os.getenv("GOOGLE_CLIENT_ID") or "").strip()


def google_configurado() -> bool:
    return bool(client_id())


def verificar_credencial(credencial) -> dict:
    """Confere a credencial do Google e devolve {sub, email, name}.

    "sub" é o identificador fixo da conta Google (o e-mail pode mudar).
    """
    if not google_configurado():
        raise CredencialGoogleInvalida("O login com Google não está ativado neste servidor.")
    credencial = str(credencial or "").strip()
    if not credencial or len(credencial) > TAMANHO_MAXIMO:
        raise CredencialGoogleInvalida("Não recebemos a confirmação do Google. Tente de novo.")
    try:
        dados = id_token.verify_oauth2_token(
            credencial, _transporte, client_id(), clock_skew_in_seconds=10
        )
    except ValueError:
        # Assinatura errada, token vencido ou emitido para outro site.
        raise CredencialGoogleInvalida(
            "Não foi possível confirmar o login com o Google. Clique de novo em Entrar com Google."
        )
    email = str(dados.get("email") or "").strip().lower()
    if not email or not dados.get("email_verified"):
        raise CredencialGoogleInvalida(
            "O e-mail desta conta Google ainda não foi verificado pelo Google."
        )
    return {"sub": str(dados["sub"]), "email": email, "name": str(dados.get("name") or "").strip()}
