"""Envio do código de recuperação de senha pelo WhatsApp.

Dois provedores, ambos oficiais (serviços que imitam o WhatsApp Web quebram
as regras do WhatsApp e podem fazer o número ser bloqueado):

- "meta": API oficial da Meta (WhatsApp Business Platform / Cloud API).
    WHATSAPP_TOKEN         token de acesso do app na Meta
    WHATSAPP_PHONE_ID      identificador do número que envia (Phone number ID)
    WHATSAPP_TEMPLATE      opcional: modelo de autenticação aprovado. Com ele,
                           funciona a qualquer hora. Sem ele, vai uma mensagem
                           de texto livre, que a Meta só entrega a quem mandou
                           mensagem para o número nas últimas 24 horas (a
                           "janela de atendimento"; bom para demonstração).
    WHATSAPP_IDIOMA        idioma do modelo (padrão: pt_BR)
    WHATSAPP_API_VERSAO    versão da API da Meta (padrão: v23.0)

- "twilio": a Twilio como intermediária. No ambiente de testes (Sandbox /
  "Try out WhatsApp") funciona sem conta na Meta, para números que mandaram
  "join <código>" ao número da Twilio.
    TWILIO_ACCOUNT_SID         identificador da conta (começa com "AC")
    TWILIO_AUTH_TOKEN          senha da API (nunca vai para o GitHub)
    TWILIO_WHATSAPP_FROM       número que envia, ex.: +14155238886 (Sandbox)
    TWILIO_CONTENT_SID         opcional: modelo de mensagem ("HX" + 32
                               letras/números). Sem ele, vai uma mensagem
                               livre em português, que o Sandbox aceita para
                               quem conversou com o número dele nas últimas
                               24 horas (o "join" já conta).
    TWILIO_CONTENT_VARIAVEIS   variáveis do modelo, com {codigo} no lugar do
                               código. Padrão: {"1": "SETHO", "2": "{codigo}"}
                               (modelo "Your {{1}} code is {{2}}")

WHATSAPP_PROVEDORES define a ordem de tentativa (padrão: "meta,twilio"): o
primeiro configurado envia; se falhar, tenta o próximo.

Plano B: se nenhum enviar, o código é escrito no terminal (log) do backend,
igual ao e-mail. Assim a recuperação pode ser demonstrada sem configuração.
"""

import json
import logging
import os
import re
import urllib.error
import urllib.request

from twilio_api import FalhaTwilio, credenciais_configuradas, enviar_mensagem, numero_e164

log = logging.getLogger(__name__)

TIMEOUT = 15  # segundos


class FalhaEnvio(Exception):
    """A Meta não aceitou o envio (ou a configuração está faltando)."""


def whatsapp_configurado() -> bool:
    """Meta configurada: token e número. O modelo é opcional (ver acima)."""
    return all(os.getenv(k) for k in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID"))


def _corpo_da_mensagem(destino: str, codigo: str) -> dict:
    """Formato da Meta para modelo de autenticação com botão "copiar código":
    o código vai duas vezes, no texto e no botão."""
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
        # Sem modelo: texto livre. Fora da janela de 24 horas a Meta recusa
        # (erro 131047) e o código cai no plano B (log).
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
        # A Meta explica o motivo no corpo (ex.: número fora da lista de teste).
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
        # Com modelo aprovado: funciona a qualquer hora.
        variaveis = os.getenv("TWILIO_CONTENT_VARIAVEIS") or '{"1": "SETHO", "2": "{codigo}"}'
        try:
            valores = {k: str(v).replace("{codigo}", codigo) for k, v in json.loads(variaveis).items()}
        except (ValueError, AttributeError):
            raise FalhaEnvio("TWILIO_CONTENT_VARIAVEIS precisa ser um JSON, ex.: {\"1\": \"SETHO\", \"2\": \"{codigo}\"}")
        campos["ContentSid"] = modelo
        campos["ContentVariables"] = json.dumps(valores)
    else:
        # Sem modelo: mensagem livre. Algumas contas (ex.: Sandbox novo da
        # Twilio) recusam com o erro 21654 "ContentSid Required"; aí o código
        # cai no plano B. Por isso a tela só oferece WhatsApp com modelo.
        if modelo:
            log.warning("TWILIO_CONTENT_SID não parece um modelo válido (HX + 32 caracteres): usando mensagem livre")
        campos["Body"] = texto_do_codigo(codigo, minutos)

    try:
        enviar_mensagem(campos)
    except FalhaTwilio as erro:
        raise FalhaEnvio(str(erro))


PROVEDORES = {"meta": _meta, "twilio": _twilio}


def whatsapp_disponivel() -> bool:
    """Dá para oferecer WhatsApp na tela? Meta configurada, ou Twilio com um
    modelo (HX) válido. Mensagem livre não conta: muitas contas a recusam."""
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
    """Envia o código para o WhatsApp da conta. Devolve quem enviou ("meta",
    "twilio") ou "terminal" (plano B).

    `telefone` é o guardado no banco (DDD + número, sem o 55): o código do
    Brasil é colocado aqui, como no link wa.me da tela.
    """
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
