"""Envio de e-mails do SETHO (hoje: código de recuperação de senha)."""

import json
import logging
import os
import smtplib
import ssl
import urllib.error
import urllib.request
from email.message import EmailMessage

log = logging.getLogger(__name__)

NOME_REMETENTE = "SETHO"
TIMEOUT = 15


class FalhaEnvio(Exception):
    """Um provedor não conseguiu enviar; o próximo da lista é tentado."""


def _gmail(para: str, assunto: str, texto: str, html: str | None) -> None:
    usuario = os.getenv("GMAIL_USUARIO")
    senha = os.getenv("GMAIL_SENHA_APP")
    if not usuario or not senha:
        raise FalhaEnvio("GMAIL_USUARIO ou GMAIL_SENHA_APP não configurados")

    msg = EmailMessage()
    msg["From"] = f"{NOME_REMETENTE} <{usuario}>"
    msg["To"] = para
    msg["Subject"] = assunto
    msg.set_content(texto)
    if html:
        msg.add_alternative(html, subtype="html")

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=TIMEOUT,
                              context=ssl.create_default_context()) as smtp:
            smtp.login(usuario, senha.replace(" ", ""))
            smtp.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise FalhaEnvio("Gmail recusou o login: confira GMAIL_USUARIO e a senha de app")
    except (smtplib.SMTPException, OSError) as erro:
        raise FalhaEnvio(f"Gmail indisponível: {erro}")


def _brevo(para: str, assunto: str, texto: str, html: str | None) -> None:
    chave = os.getenv("BREVO_API_KEY")
    remetente = os.getenv("BREVO_REMETENTE")
    if not chave or not remetente:
        raise FalhaEnvio("BREVO_API_KEY ou BREVO_REMETENTE não configurados")

    corpo = {
        "sender": {"name": NOME_REMETENTE, "email": remetente},
        "to": [{"email": para}],
        "subject": assunto,
        "textContent": texto,
    }
    if html:
        corpo["htmlContent"] = html
    pedido = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(corpo).encode("utf-8"),
        headers={"api-key": chave, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=TIMEOUT):
            pass
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", "replace")[:200]
        raise FalhaEnvio(f"Brevo recusou ({erro.code}): {detalhe}")
    except (urllib.error.URLError, OSError) as erro:
        raise FalhaEnvio(f"Brevo indisponível: {erro}")

PROVEDORES = {"gmail": _gmail, "brevo": _brevo}


def provedores_configurados() -> list[str]:
    nomes = os.getenv("EMAIL_PROVEDORES", "gmail,brevo")
    return [n.strip().lower() for n in nomes.split(",") if n.strip().lower() in PROVEDORES]


def enviar_email(para: str, assunto: str, texto: str, html: str | None = None) -> str:
    """Tenta cada provedor na ordem; devolve o nome de quem enviou."""
    for nome in provedores_configurados():
        try:
            PROVEDORES[nome](para, assunto, texto, html)
            log.info("E-mail '%s' enviado para %s via %s", assunto, para, nome)
            return nome
        except FalhaEnvio as erro:
            log.warning("Falha ao enviar por %s: %s", nome, erro)

    print(
        "\n" + "=" * 60 +
        f"\n[SETHO] E-mail NÃO enviado (nenhum provedor disponível)."
        f"\nPara: {para}\nAssunto: {assunto}\n\n{texto}\n" + "=" * 60 + "\n",
        flush=True,
    )
    return "terminal"
