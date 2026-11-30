"""Login com conta Google ("Entrar com Google")."""

import os

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from validacao import DadoInvalido

_transporte = google_requests.Request()

TAMANHO_MAXIMO = 4096


class CredencialGoogleInvalida(DadoInvalido):
    """Vira resposta 400 com a mensagem (errorhandler de DadoInvalido no app.py)."""


def client_id() -> str:
    return (os.getenv("GOOGLE_CLIENT_ID") or "").strip()


def google_configurado() -> bool:
    return bool(client_id())


def verificar_credencial(credencial) -> dict:
    """Confere a credencial do Google e devolve {sub, email, name}."""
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
        raise CredencialGoogleInvalida(
            "Não foi possível confirmar o login com o Google. Clique de novo em Entrar com Google."
        )
    email = str(dados.get("email") or "").strip().lower()
    if not email or not dados.get("email_verified"):
        raise CredencialGoogleInvalida(
            "O e-mail desta conta Google ainda não foi verificado pelo Google."
        )
    return {"sub": str(dados["sub"]), "email": email, "name": str(dados.get("name") or "").strip()}
