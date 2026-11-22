"""Conversa com a API de mensagens da Twilio (usada pelo SMS e pelo WhatsApp).

    TWILIO_ACCOUNT_SID   identificador da conta (começa com "AC")
    TWILIO_AUTH_TOKEN    senha da API (só no .env e no Render, nunca no GitHub)

Uma mensagem é um formulário com From, To e o conteúdo (Body, ou ContentSid
para modelos do WhatsApp), enviado com "Basic Auth" (SID e token juntos).
"""

import base64
import os
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 15  # segundos


class FalhaTwilio(Exception):
    """A Twilio não aceitou a mensagem (ou a conta não está configurada)."""


def credenciais_configuradas() -> bool:
    return bool(os.getenv("TWILIO_ACCOUNT_SID") and os.getenv("TWILIO_AUTH_TOKEN"))


def numero_e164(valor: str) -> str:
    """"+14155238886", "14155238886" ou "whatsapp:+1415..." -> "+14155238886"."""
    numero = (valor or "").replace("whatsapp:", "").strip()
    return numero if numero.startswith("+") else "+" + numero


def enviar_mensagem(campos: dict) -> None:
    sid = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    if not (sid and token):
        raise FalhaTwilio("TWILIO_ACCOUNT_SID ou TWILIO_AUTH_TOKEN não configurados")
    credencial = base64.b64encode(f"{sid}:{token}".encode()).decode()
    pedido = urllib.request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        data=urllib.parse.urlencode(campos).encode("utf-8"),
        headers={
            "Authorization": f"Basic {credencial}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=TIMEOUT) as resposta:
            if resposta.status >= 300:
                raise FalhaTwilio(f"Twilio respondeu {resposta.status}")
    except urllib.error.HTTPError as erro:
        # A Twilio explica o motivo (ex.: número não verificado na conta de teste).
        detalhe = erro.read()[:300].decode("utf-8", "replace")
        raise FalhaTwilio(f"Twilio recusou ({erro.code}): {detalhe}")
    except (urllib.error.URLError, OSError) as erro:
        raise FalhaTwilio(f"Twilio indisponível: {erro}")
