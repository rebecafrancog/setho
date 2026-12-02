"""Filtros do e-mail no cadastro e confirmação por código.

1. E-mail temporário (descartável): recusado.
2. Domínio que não recebe e-mail (sem registro MX no DNS): recusado.
3. Erro de digitação em provedor conhecido ("gmial.com"): sugestão de correção.
4. Código de 6 dígitos enviado ao e-mail: a conta só é criada com o código certo.

O código não fica no banco: a API devolve um "ticket" assinado com a chave
secreta, que guarda o e-mail, a validade e o hash do código. No cadastro, o
site manda o ticket e o código digitado, e a API confere os dois.
"""

import hashlib
import hmac
import os
import secrets
import threading
import time
from difflib import get_close_matches

import dns.exception
import dns.resolver
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from validacao import DadoInvalido

VALIDADE_CODIGO = 15 * 60
MAX_ERROS_CODIGO = 5

PROVEDORES_COMUNS = [
    "gmail.com", "hotmail.com", "outlook.com", "live.com", "yahoo.com", "yahoo.com.br",
    "icloud.com", "msn.com", "uol.com.br", "bol.com.br", "terra.com.br", "ig.com.br",
    "hotmail.com.br", "outlook.com.br", "globo.com", "globomail.com", "proton.me", "protonmail.com",
]

DESCARTAVEIS = {
    "mailinator.com", "10minutemail.com", "10minutemail.net", "guerrillamail.com", "guerrillamail.net",
    "guerrillamailblock.com", "sharklasers.com", "grr.la", "yopmail.com", "yopmail.net", "yopmail.fr",
    "temp-mail.org", "tempmail.com", "tempmail.net", "tempmailo.com", "temp-mail.io", "tempr.email",
    "dispostable.com", "trashmail.com", "trashmail.de", "getnada.com", "nada.email", "maildrop.cc",
    "mohmal.com", "throwawaymail.com", "fakeinbox.com", "mintemail.com", "mytemp.email",
    "emailondeck.com", "moakt.com", "mailnesia.com", "spamgourmet.com", "burnermail.io",
    "tempail.com", "emailfake.com", "fakemail.net", "mailcatch.com", "inboxkitten.com",
    "1secmail.com", "1secmail.net", "1secmail.org", "linshiyouxiang.net", "tmail.ws", "tmpmail.org",
    "tmpmail.net", "minuteinbox.com", "discard.email", "spambox.us", "mailpoof.com", "33mail.com",
    "harakirimail.com", "mail.tm", "emltmp.com", "luxusmail.org", "dropmail.me", "cs.email",
}


def _ligado(nome: str, padrao: str = "1") -> bool:
    return os.getenv(nome, padrao).strip() not in ("0", "false", "")


def verificar_dominio_ligado() -> bool:
    return _ligado("EMAIL_VERIFICAR_DOMINIO")


def confirmacao_ligada() -> bool:
    return _ligado("EMAIL_CONFIRMAR_CADASTRO")


def dominio_de(email: str) -> str:
    return email.rsplit("@", 1)[-1].lower()


def sugestao(email: str) -> str | None:
    """'ana@gmial.com' → 'ana@gmail.com' (só para provedores conhecidos)."""
    dominio = dominio_de(email)
    if dominio in PROVEDORES_COMUNS:
        return None
    parecido = get_close_matches(dominio, PROVEDORES_COMUNS, n=1, cutoff=0.8)
    return f"{email.rsplit('@', 1)[0]}@{parecido[0]}" if parecido else None


_cache_dns: dict[str, tuple[float, bool | None]] = {}
_trava_dns = threading.Lock()


def dominio_recebe_email(dominio: str) -> bool | None:
    """True/False pelo registro MX do domínio; None se o DNS não respondeu (não bloqueia)."""
    agora = time.time()
    with _trava_dns:
        guardado = _cache_dns.get(dominio)
        if guardado and agora - guardado[0] < 3600:
            return guardado[1]
    try:
        respostas = dns.resolver.resolve(dominio, "MX", lifetime=4)
        recebe = any(str(r.exchange).rstrip(".") for r in respostas)  # MX "." = não recebe
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        recebe = False
    except (dns.exception.Timeout, dns.exception.DNSException):
        return None
    with _trava_dns:
        _cache_dns[dominio] = (agora, recebe)
    return recebe


def filtrar_email(email: str) -> None:
    """Levanta DadoInvalido se o e-mail for temporário ou o domínio não receber e-mails."""
    dominio = dominio_de(email)
    if dominio in DESCARTAVEIS or any(dominio.endswith("." + d) for d in DESCARTAVEIS):
        raise DadoInvalido("E-mails temporários não são aceitos. Use um e-mail que você acessa sempre.")
    if verificar_dominio_ligado() and dominio_recebe_email(dominio) is False:
        dica = sugestao(email)
        texto = f"O domínio “{dominio}” não recebe e-mails. Confira o que vem depois do @."
        if dica:
            texto += f" Você quis dizer {dica}?"
        raise DadoInvalido(texto)


# ---------- código de confirmação ----------
_erros: dict[str, int] = {}
_trava_erros = threading.Lock()


def _segredo() -> str:
    return os.getenv("JWT_SECRET_KEY", "")


def _serializador() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(_segredo(), salt="setho-confirmar-email")


def _hash(email: str, codigo: str) -> str:
    return hmac.new(_segredo().encode(), f"{email}:{codigo}".encode(), hashlib.sha256).hexdigest()


def novo_codigo(email: str) -> tuple[str, str]:
    """Devolve (código de 6 dígitos, ticket assinado)."""
    codigo = f"{secrets.randbelow(1_000_000):06d}"
    ticket = _serializador().dumps({"e": email, "h": _hash(email, codigo), "id": secrets.token_hex(8)})
    return codigo, ticket


def conferir_codigo(email: str, ticket, codigo) -> None:
    """Levanta DadoInvalido se o ticket/código não confirmarem este e-mail."""
    if not ticket or not codigo:
        raise DadoInvalido("Confirme o seu e-mail com o código que enviamos.")
    try:
        dados = _serializador().loads(str(ticket), max_age=VALIDADE_CODIGO)
    except SignatureExpired:
        raise DadoInvalido("O código expirou. Peça um novo código.")
    except BadSignature:
        raise DadoInvalido("Confirmação inválida. Peça um novo código.")
    if dados.get("e") != email:
        raise DadoInvalido("O código foi enviado para outro e-mail. Peça um novo código.")
    with _trava_erros:
        if _erros.get(dados["id"], 0) >= MAX_ERROS_CODIGO:
            raise DadoInvalido("Erros demais com este código. Peça um novo código.")
    if not hmac.compare_digest(dados["h"], _hash(email, str(codigo).strip())):
        with _trava_erros:
            _erros[dados["id"]] = _erros.get(dados["id"], 0) + 1
        raise DadoInvalido("Código incorreto. Confira o código que chegou no seu e-mail.")


def limpar() -> None:
    with _trava_erros:
        _erros.clear()
    with _trava_dns:
        _cache_dns.clear()
