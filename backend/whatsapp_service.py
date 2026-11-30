"""Envio do código de recuperação de senha pelo WhatsApp."""

import json
import logging
import os
import re
import urllib.error
import urllib.request

from twilio_api import FalhaTwilio, credenciais_configuradas, enviar_mensagem, numero_e164

log = logging.getLogger(__name__)

TIMEOUT = 15


class FalhaEnvio(Exception):
    """A Meta não aceitou o envio (ou a configuração está faltando)."""


def whatsapp_configurado() -> bool:
    """Meta configurada: token e número."""
    return all(os.getenv(k) for k in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID"))


def _corpo_da_mensagem(destino: str, codigo: str) -> dict:
    return {
        "messaging_product": "whatsapp",
        "to": destino,
        "type": "template",
        "template": {
            "name": os.getenv("WHATSAPP_TEMPLATE"),
            "language": {"code": os.getenv("WHATSAPP_IDIOMA", "pt_BR")},
            "components": [
                {"type": "body", "parameters": [{"type": "text", "text": codigo}]},
                {
                    "type": "button",
                    "sub_type": "url",
                    "index": "0",
                    "parameters": [{"type": "text", "text": codigo}],
                },
            ],
        },
    }


def _meta(destino: str, codigo: str, minutos: int = 15) -> None:
    if not whatsapp_configurado():
        raise FalhaEnvio("WHATSAPP_TOKEN ou WHATSAPP_PHONE_ID não configurados")
    if (os.getenv("WHATSAPP_TEMPLATE") or "").strip():
        corpo = _corpo_da_mensagem(destino, codigo)
    else:
        corpo = {
            "messaging_product": "whatsapp",
            "to": destino,
            "type": "text",
            "text": {"body": texto_do_codigo(codigo, minutos), "preview_url": False},
        }
    versao = os.getenv("WHATSAPP_API_VERSAO", "v23.0")
    url = f"https://graph.facebook.com/{versao}/{os.getenv('WHATSAPP_PHONE_ID')}/messages"
    pedido = urllib.request.Request(
        url,
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {os.getenv('WHATSAPP_TOKEN')}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=TIMEOUT) as resposta:
            if resposta.status >= 300:
                raise FalhaEnvio(f"Meta respondeu {resposta.status}")
    except urllib.error.HTTPError as erro:
        detalhe = erro.read()[:300].decode("utf-8", "replace")
        raise FalhaEnvio(f"Meta recusou ({erro.code}): {detalhe}")
    except (urllib.error.URLError, OSError) as erro:
        raise FalhaEnvio(f"Meta indisponível: {erro}")

MODELO_TWILIO = re.compile(r"^HX[0-9a-fA-F]{32}$")


def texto_do_codigo(codigo: str, minutos: int) -> str:
    """Mensagem livre (sem modelo), em português."""
    return (
        f"SETHO: seu código para criar uma nova senha é {codigo}. "
        f"Ele vale por {minutos} minutos. Se não foi você que pediu, ignore esta mensagem."
    )


def _twilio(destino: str, codigo: str, minutos: int = 15) -> None:
    origem = os.getenv("TWILIO_WHATSAPP_FROM") or ""
    modelo = (os.getenv("TWILIO_CONTENT_SID") or "").strip()
    if not (credenciais_configuradas() and origem.strip()):
        raise FalhaEnvio("TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN ou TWILIO_WHATSAPP_FROM não configurados")

    campos = {
        "From": "whatsapp:" + numero_e164(origem),
        "To": "whatsapp:+" + destino,
    }
    if MODELO_TWILIO.match(modelo):
        variaveis = os.getenv("TWILIO_CONTENT_VARIAVEIS") or '{"1": "SETHO", "2": "{codigo}"}'
        try:
            valores = {k: str(v).replace("{codigo}", codigo) for k, v in json.loads(variaveis).items()}
        except (ValueError, AttributeError):
            raise FalhaEnvio("TWILIO_CONTENT_VARIAVEIS precisa ser um JSON, ex.: {\"1\": \"SETHO\", \"2\": \"{codigo}\"}")
        campos["ContentSid"] = modelo
        campos["ContentVariables"] = json.dumps(valores)
    else:
        if modelo:
            log.warning("TWILIO_CONTENT_SID não parece um modelo válido (HX + 32 caracteres): usando mensagem livre")
        campos["Body"] = texto_do_codigo(codigo, minutos)

    try:
        enviar_mensagem(campos)
    except FalhaTwilio as erro:
        raise FalhaEnvio(str(erro))

PROVEDORES = {"meta": _meta, "twilio": _twilio}


def whatsapp_disponivel() -> bool:
    """Dá para oferecer WhatsApp na tela?"""
    twilio_com_modelo = (
        credenciais_configuradas()
        and bool((os.getenv("TWILIO_WHATSAPP_FROM") or "").strip())
        and bool(MODELO_TWILIO.match((os.getenv("TWILIO_CONTENT_SID") or "").strip()))
    )
    return whatsapp_configurado() or twilio_com_modelo


def provedores_configurados() -> list[str]:
    nomes = os.getenv("WHATSAPP_PROVEDORES", "meta,twilio")
    return [n.strip().lower() for n in nomes.split(",") if n.strip().lower() in PROVEDORES]


def enviar_codigo_whatsapp(telefone: str, codigo: str, nome: str = "", minutos: int = 15) -> str:
    """Envia o código para o WhatsApp da conta."""
    destino = "55" + "".join(c for c in str(telefone) if c.isdigit())
    for nome_provedor in provedores_configurados():
        try:
            PROVEDORES[nome_provedor](destino, codigo, minutos)
            log.info("Código de recuperação enviado por WhatsApp para +%s via %s", destino, nome_provedor)
            return nome_provedor
        except FalhaEnvio as erro:
            log.warning("WhatsApp não enviado por %s: %s", nome_provedor, erro)

    print(
        "\n" + "=" * 60 +
        "\n[SETHO] WhatsApp NÃO enviado (nenhum provedor configurado ou todos recusaram)."
        f"\nPara: +{destino} ({nome})\nCódigo de recuperação: {codigo}\n" + "=" * 60 + "\n",
        flush=True,
    )
    return "terminal"
