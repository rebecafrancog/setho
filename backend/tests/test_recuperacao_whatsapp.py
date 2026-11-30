"""Recuperação de senha com o código enviado pelo WhatsApp da conta."""

import io
import json
import urllib.error

import pytest

import whatsapp_service
from models import User, db
from routes import auth_routes

EMAIL = "usuario@setho.com"  # conta de demonstração, WhatsApp (83) 98888-0001
CONFIGURACOES = (
    "WHATSAPP_PROVEDORES", "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_TEMPLATE",
    "WHATSAPP_IDIOMA", "WHATSAPP_API_VERSAO", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN",
    "TWILIO_WHATSAPP_FROM", "TWILIO_CONTENT_SID", "TWILIO_CONTENT_VARIAVEIS", "TWILIO_SMS_FROM",
)


@pytest.fixture(autouse=True)
def sem_configuracao_real(monkeypatch):
    """Ignora as chaves do .env: nenhum teste manda WhatsApp de verdade."""
    for chave in CONFIGURACOES:
        monkeypatch.delenv(chave, raising=False)


@pytest.fixture()
def envios(monkeypatch):
    """Mock: guarda o que seria enviado por WhatsApp e por e-mail."""
    caixa = {"whatsapp": [], "email": []}
    monkeypatch.setattr(
        auth_routes, "enviar_codigo_whatsapp",
        lambda telefone, codigo, nome="", minutos=15: caixa["whatsapp"].append((telefone, codigo)) or "teste",
    )
    monkeypatch.setattr(
        auth_routes, "enviar_email",
        lambda para, assunto, texto, html=None: caixa["email"].append((para, texto)) or "teste",
    )
    return caixa


def _pedir(client, canal, email=EMAIL):
    return client.post("/auth/forgot", json={"email": email, "canal": canal})


def test_codigo_vai_para_o_whatsapp_da_conta_e_troca_a_senha(client, envios):
    r = _pedir(client, "whatsapp")
    assert r.status_code == 200 and "WhatsApp" in r.get_json()["message"]
    assert envios["email"] == []
    telefone, codigo = envios["whatsapp"][-1]
    assert telefone == "83988880001" and len(codigo) == 6
    r = client.post("/auth/reset", json={"email": EMAIL, "code": codigo, "password": "Nova@senha1"})
    assert r.status_code == 200
    assert client.post("/auth/login", json={"email": EMAIL, "password": "Nova@senha1"}).status_code == 200


def test_sem_canal_continua_sendo_por_email(client, envios):
    assert client.post("/auth/forgot", json={"email": EMAIL}).status_code == 200
    assert envios["whatsapp"] == [] and envios["email"][-1][0] == EMAIL


def test_canal_desconhecido_e_recusado(client, envios):
    assert _pedir(client, "telegrama").status_code == 400


def test_mesma_resposta_exista_ou_nao_a_conta(client, envios):
    # Nem a mensagem nem o número entregam se o e-mail tem conta no SETHO.
    existe = _pedir(client, "whatsapp").get_json()
    nao_existe = _pedir(client, "whatsapp", "ninguem@setho.com").get_json()
    assert existe == nao_existe
    assert "8888" not in json.dumps(existe)
    assert len(envios["whatsapp"]) == 1


def test_conta_sem_whatsapp_recebe_por_email(client, app, envios):
    with app.app_context():
        User.query.filter_by(email=EMAIL).first().phone = None
        db.session.commit()
    _pedir(client, "whatsapp")
    assert envios["whatsapp"] == [] and envios["email"][-1][0] == EMAIL


# ---------- o serviço que fala com a Meta ----------

class _Resposta:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture()
def meta_configurada(monkeypatch):
    monkeypatch.setenv("WHATSAPP_TOKEN", "token-de-teste")
    monkeypatch.setenv("WHATSAPP_PHONE_ID", "123456")
    monkeypatch.setenv("WHATSAPP_TEMPLATE", "codigo_setho")
    monkeypatch.setenv("WHATSAPP_API_VERSAO", "v23.0")


def test_envia_no_formato_da_meta(monkeypatch, meta_configurada):
    pedidos = []
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "123456") == "meta"
    pedido = pedidos[0]
    assert pedido.full_url == "https://graph.facebook.com/v23.0/123456/messages"
    assert pedido.get_header("Authorization") == "Bearer token-de-teste"
    corpo = json.loads(pedido.data)
    assert corpo["to"] == "5583988880001"  # o 55 do Brasil é colocado aqui
    assert corpo["template"]["name"] == "codigo_setho"
    assert corpo["template"]["language"]["code"] == "pt_BR"
    # Modelo de autenticação: o código vai no texto E no botão "copiar código".
    textos = [p["text"] for c in corpo["template"]["components"] for p in c["parameters"]]
    assert textos == ["123456", "123456"]


def test_sem_configuracao_o_codigo_aparece_no_terminal(monkeypatch, capsys):
    for chave in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_TEMPLATE"):
        monkeypatch.delenv(chave, raising=False)
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "654321", "Lucas") == "terminal"
    saida = capsys.readouterr().out
    assert "654321" in saida and "+5583988880001" in saida


def test_meta_recusa_e_o_codigo_aparece_no_terminal(monkeypatch, capsys, meta_configurada):
    def recusa(pedido, timeout):
        raise urllib.error.HTTPError(pedido.full_url, 400, "Bad Request", {},
                                     io.BytesIO(b'{"error":{"message":"Recipient not in allowed list"}}'))
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen", recusa)
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "111222") == "terminal"
    assert "111222" in capsys.readouterr().out


# ---------- Twilio ----------

MODELO = "HX" + "0123456789abcdef" * 2  # formato de um modelo de verdade


@pytest.fixture()
def twilio_configurada(monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "segredo")
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    monkeypatch.setenv("TWILIO_CONTENT_SID", MODELO)


def test_twilio_envia_no_formato_dela(monkeypatch, twilio_configurada):
    import base64
    from urllib.parse import parse_qs

    pedidos = []
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    # Sem a Meta configurada, a Twilio (2ª da lista) é quem envia.
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "123456") == "twilio"
    pedido = pedidos[0]
    assert pedido.full_url == "https://api.twilio.com/2010-04-01/Accounts/AC123/Messages.json"
    assert pedido.get_header("Authorization") == "Basic " + base64.b64encode(b"AC123:segredo").decode()
    campos = {k: v[0] for k, v in parse_qs(pedido.data.decode()).items()}
    assert campos["From"] == "whatsapp:+14155238886"
    assert campos["To"] == "whatsapp:+5583988880001"
    assert campos["ContentSid"] == MODELO
    # Modelo do Sandbox "Your {{1}} code is {{2}}": nome e código.
    assert json.loads(campos["ContentVariables"]) == {"1": "SETHO", "2": "123456"}


def test_twilio_aceita_variaveis_de_outro_modelo(monkeypatch, twilio_configurada):
    from urllib.parse import parse_qs

    monkeypatch.setenv("TWILIO_CONTENT_VARIAVEIS", '{"1": "{codigo}"}')
    pedidos = []
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    whatsapp_service.enviar_codigo_whatsapp("83988880001", "777888")
    campos = {k: v[0] for k, v in parse_qs(pedidos[0].data.decode()).items()}
    assert json.loads(campos["ContentVariables"]) == {"1": "777888"}


def test_meta_falha_e_a_twilio_envia(monkeypatch, meta_configurada, twilio_configurada):
    usados = []

    def responde(pedido, timeout):
        usados.append(pedido.full_url)
        if "graph.facebook.com" in pedido.full_url:
            raise urllib.error.URLError("fora do ar")
        return _Resposta()

    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen", responde)
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "123456") == "twilio"
    assert len(usados) == 2


def test_ordem_dos_provedores_pode_mudar(monkeypatch, meta_configurada, twilio_configurada):
    monkeypatch.setenv("WHATSAPP_PROVEDORES", "twilio,meta")
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen", lambda pedido, timeout: _Resposta())
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "123456") == "twilio"


def test_twilio_recusa_numero_fora_do_sandbox_e_cai_no_terminal(monkeypatch, capsys, twilio_configurada):
    def recusa(pedido, timeout):
        raise urllib.error.HTTPError(pedido.full_url, 400, "Bad Request", {},
                                     io.BytesIO(b'{"code": 63015, "message": "not joined sandbox"}'))
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen", recusa)
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "333444") == "terminal"
    assert "333444" in capsys.readouterr().out


def test_twilio_sem_modelo_manda_mensagem_livre_em_portugues(monkeypatch, twilio_configurada):
    from urllib.parse import parse_qs

    monkeypatch.delenv("TWILIO_CONTENT_SID")
    pedidos = []
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "246810", minutos=15) == "twilio"
    campos = {k: v[0] for k, v in parse_qs(pedidos[0].data.decode()).items()}
    assert "ContentSid" not in campos
    assert "246810" in campos["Body"] and "15 minutos" in campos["Body"] and "SETHO" in campos["Body"]


@pytest.mark.parametrize("invalido", ["HX...", "HX123", "S...", "MX" + "a" * 32])
def test_twilio_com_modelo_invalido_usa_mensagem_livre(monkeypatch, twilio_configurada, invalido):
    from urllib.parse import parse_qs

    monkeypatch.setenv("TWILIO_CONTENT_SID", invalido)
    pedidos = []
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    whatsapp_service.enviar_codigo_whatsapp("83988880001", "135790")
    campos = {k: v[0] for k, v in parse_qs(pedidos[0].data.decode()).items()}
    assert "ContentSid" not in campos and "135790" in campos["Body"]


def test_rota_manda_a_validade_do_codigo(client, monkeypatch):
    recebidos = []
    monkeypatch.setattr(auth_routes, "enviar_codigo_whatsapp",
                        lambda telefone, codigo, nome="", minutos=0: recebidos.append(minutos) or "teste")
    client.post("/auth/forgot", json={"email": EMAIL, "canal": "whatsapp"})
    assert recebidos == [15]



# ---------- Meta sem modelo: texto livre ----------

def test_meta_sem_modelo_manda_texto_livre_em_portugues(monkeypatch, meta_configurada):
    monkeypatch.delenv("WHATSAPP_TEMPLATE")
    pedidos = []
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen",
                        lambda pedido, timeout: pedidos.append(pedido) or _Resposta())
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "975310", minutos=15) == "meta"
    corpo = json.loads(pedidos[0].data)
    assert corpo["type"] == "text" and "template" not in corpo
    assert corpo["to"] == "5583988880001"
    assert "975310" in corpo["text"]["body"] and "15 minutos" in corpo["text"]["body"]


def test_meta_fora_da_janela_de_24h_cai_no_terminal(monkeypatch, capsys, meta_configurada):
    monkeypatch.delenv("WHATSAPP_TEMPLATE")

    def recusa(pedido, timeout):
        raise urllib.error.HTTPError(pedido.full_url, 400, "Bad Request", {},
                                     io.BytesIO(b'{"error": {"code": 131047, "message": "Re-engagement message"}}'))
    monkeypatch.setattr(whatsapp_service.urllib.request, "urlopen", recusa)
    assert whatsapp_service.enviar_codigo_whatsapp("83988880001", "864200") == "terminal"
    assert "864200" in capsys.readouterr().out


def test_tela_oferece_whatsapp_com_a_meta_mesmo_sem_modelo(client, monkeypatch):
    monkeypatch.setenv("WHATSAPP_TOKEN", "token-de-teste")
    monkeypatch.setenv("WHATSAPP_PHONE_ID", "123456")
    assert client.get("/auth/canais-recuperacao").get_json()["whatsapp"] is True
