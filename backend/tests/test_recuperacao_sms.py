"""Recuperação de senha com o código enviado por SMS (Twilio)."""

import io
import urllib.error
import urllib.request
from urllib.parse import parse_qs

import pytest

import sms_service
from models import User, db
from routes import auth_routes

EMAIL = "usuario@setho.com"  # conta de demonstração, celular (83) 98888-0001
CONFIGURACOES = (
    "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_SMS_FROM", "TWILIO_WHATSAPP_FROM",
    "TWILIO_CONTENT_SID", "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_TEMPLATE",
)


@pytest.fixture(autouse=True)
def sem_configuracao_real(monkeypatch):
    """Ignora as chaves do .env: nenhum teste manda SMS de verdade."""
    for chave in CONFIGURACOES:
        monkeypatch.delenv(chave, raising=False)


@pytest.fixture()
def envios(monkeypatch):
    caixa = {"sms": [], "email": []}
    monkeypatch.setattr(auth_routes, "enviar_codigo_sms",
                        lambda telefone, codigo, nome="", minutos=15: caixa["sms"].append((telefone, codigo)) or "teste")
    monkeypatch.setattr(auth_routes, "enviar_email",
                        lambda para, assunto, texto, html=None: caixa["email"].append(para) or "teste")
    return caixa


@pytest.fixture()
def sms_configurado(monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "segredo")
    monkeypatch.setenv("TWILIO_SMS_FROM", "+15005550006")


class _Resposta:
    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_codigo_vai_por_sms_e_troca_a_senha(client, envios):
    r = client.post("/auth/forgot", json={"email": EMAIL, "canal": "sms"})
    assert r.status_code == 200 and "SMS" in r.get_json()["message"]
    telefone, codigo = envios["sms"][-1]
    assert telefone == "83988880001" and envios["email"] == []
    r = client.post("/auth/reset", json={"email": EMAIL, "code": codigo, "password": "Nova@senha1"})
    assert r.status_code == 200


def test_telefone_fixo_recebe_por_email(client, app, envios):
    with app.app_context():
        User.query.filter_by(email=EMAIL).first().phone = "8332221111"  # fixo: 10 números
        db.session.commit()
    client.post("/auth/forgot", json={"email": EMAIL, "canal": "sms"})
    assert envios["sms"] == [] and envios["email"] == [EMAIL]


def test_mesma_resposta_exista_ou_nao_a_conta(client, envios):
    existe = client.post("/auth/forgot", json={"email": EMAIL, "canal": "sms"}).get_json()
    nao_existe = client.post("/auth/forgot", json={"email": "ninguem@setho.com", "canal": "sms"}).get_json()
    assert existe == nao_existe and len(envios["sms"]) == 1


@pytest.mark.parametrize("telefone,e_celular", [
    ("83988880001", True), ("8332221111", False), ("", False), (None, False), ("83888880001", False),
])
def test_so_celular_recebe_sms(telefone, e_celular):
    assert sms_service.celular(telefone) is e_celular


def test_sms_no_formato_da_twilio(monkeypatch, sms_configurado):
    pedidos = []
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    assert sms_service.enviar_codigo_sms("83988880001", "123456", minutos=15) == "twilio"
    pedido = pedidos[0]
    assert pedido.full_url == "https://api.twilio.com/2010-04-01/Accounts/AC123/Messages.json"
    campos = {k: v[0] for k, v in parse_qs(pedido.data.decode()).items()}
    assert campos["From"] == "+15005550006" and campos["To"] == "+5583988880001"
    assert "123456" in campos["Body"] and "15 min" in campos["Body"]
    # Sem acentos e curto: cabe num SMS só (até 160 caracteres).
    assert campos["Body"].isascii() and len(campos["Body"]) <= 160


def test_sem_configuracao_o_codigo_aparece_no_terminal(capsys):
    assert sms_service.enviar_codigo_sms("83988880001", "654321", "Lucas") == "terminal"
    assert "654321" in capsys.readouterr().out


def test_twilio_recusa_e_o_codigo_aparece_no_terminal(monkeypatch, capsys, sms_configurado):
    def recusa(pedido, timeout):
        raise urllib.error.HTTPError(pedido.full_url, 400, "Bad Request", {},
                                     io.BytesIO(b'{"code": 21608, "message": "unverified number"}'))
    monkeypatch.setattr(urllib.request, "urlopen", recusa)
    assert sms_service.enviar_codigo_sms("83988880001", "111222") == "terminal"
    assert "111222" in capsys.readouterr().out


def test_tela_so_oferece_o_que_esta_configurado(client, monkeypatch):
    assert client.get("/auth/canais-recuperacao").get_json() == {"email": True, "sms": False, "whatsapp": False}
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "segredo")
    monkeypatch.setenv("TWILIO_SMS_FROM", "+15005550006")
    assert client.get("/auth/canais-recuperacao").get_json()["sms"] is True
    # WhatsApp pela Twilio só aparece com um modelo HX válido.
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "+14155238886")
    monkeypatch.setenv("TWILIO_CONTENT_SID", "HX...")
    assert client.get("/auth/canais-recuperacao").get_json()["whatsapp"] is False
    monkeypatch.setenv("TWILIO_CONTENT_SID", "HX" + "0123456789abcdef" * 2)
    assert client.get("/auth/canais-recuperacao").get_json()["whatsapp"] is True
