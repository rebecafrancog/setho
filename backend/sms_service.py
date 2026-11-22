"""Envio do código de recuperação de senha por SMS, pela Twilio.

    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN   a conta Twilio (ver twilio_api.py)
    TWILIO_SMS_FROM                          número da Twilio que envia o SMS

Na conta de teste (Trial) da Twilio: o SMS só chega a números verificados
em "Verified Caller IDs" e começa com "Sent from your Twilio trial account".
Em qualquer conta, o envio para o Brasil precisa estar liberado em
Messaging > Settings > Geo permissions.

Plano B: sem configuração, ou se a Twilio recusar, o código é escrito no
terminal (log) do backend, junto com o motivo.
"""

import logging
import os

from twilio_api import FalhaTwilio, credenciais_configuradas, enviar_mensagem, numero_e164

log = logging.getLogger(__name__)


def sms_configurado() -> bool:
    """A Twilio tem as chaves e o número? (A tela só oferece SMS se sim.)"""
    return credenciais_configuradas() and bool(os.getenv("TWILIO_SMS_FROM"))


def celular(telefone: str) -> bool:
    """Telefone guardado no banco (DDD + número): celular tem 11 números e o
    terceiro é 9. Fixo (10 números) não recebe SMS."""
    numeros = "".join(c for c in str(telefone or "") if c.isdigit())
    return len(numeros) == 11 and numeros[2] == "9"


def texto_do_codigo(codigo: str, minutos: int) -> str:
    # Curto e sem acentos: cabe em 1 SMS (até 160 caracteres). Com acentos o
    # limite cai para cerca de 70, e a mensagem viraria 2 SMS (custo dobrado).
    return (
        f"SETHO: seu codigo para criar uma nova senha e {codigo}. "
        f"Vale por {minutos} min. Nao compartilhe com ninguem."
    )


def enviar_codigo_sms(telefone: str, codigo: str, nome: str = "", minutos: int = 15) -> str:
    """Envia o código por SMS. Devolve "twilio" ou "terminal" (plano B)."""
    destino = "+55" + "".join(c for c in str(telefone) if c.isdigit())
    try:
        if not sms_configurado():
            raise FalhaTwilio("TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN ou TWILIO_SMS_FROM não configurados")
        enviar_mensagem({
            "From": numero_e164(os.getenv("TWILIO_SMS_FROM")),
            "To": destino,
            "Body": texto_do_codigo(codigo, minutos),
        })
        log.info("Código de recuperação enviado por SMS para %s", destino)
        return "twilio"
    except FalhaTwilio as erro:
        log.warning("SMS não enviado: %s", erro)

    print(
        "\n" + "=" * 60 +
        "\n[SETHO] SMS NÃO enviado (Twilio não configurada ou recusou)."
        f"\nPara: {destino} ({nome})\nCódigo de recuperação: {codigo}\n" + "=" * 60 + "\n",
        flush=True,
    )
    return "terminal"
