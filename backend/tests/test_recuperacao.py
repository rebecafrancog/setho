"""Recuperação de senha por código e encerramento de sessões antigas."""

import re
from datetime import datetime, timedelta

import pytest

import email_service
from models import PasswordResetToken, db
from routes import auth_routes
from tests.conftest import auth

EMAIL = "usuario@setho.com"


@pytest.fixture()
def caixa(monkeypatch):
    """Substitui o envio real (mock): guarda cada e-mail numa lista."""
    enviados = []

    def falso(para, assunto, texto, html=None):
        enviados.append({"para": para, "texto": texto})
        return "teste"

    monkeypatch.setattr(auth_routes, "enviar_email", falso)
    return enviados


def pedir_codigo(client, caixa, email=EMAIL):
    r = client.post("/auth/forgot", json={"email": email})
    assert r.status_code == 200
    return re.search(r"\b(\d{6})\b", caixa[-1]["texto"]).group(1)


def redefinir(client, codigo, senha="Nova@senha1", email=EMAIL):
    return client.post("/auth/reset", json={"email": email, "code": codigo, "password": senha})


def login(client, senha, email=EMAIL):
    return client.post("/auth/login", json={"email": email, "password": senha}).status_code


def test_fluxo_completo_troca_a_senha(client, caixa):
    codigo = pedir_codigo(client, caixa)
    assert caixa[-1]["para"] == EMAIL
    assert redefinir(client, codigo).status_code == 200
    assert login(client, "Nova@senha1") == 200
    assert login(client, "123456") == 401


def test_email_inexistente_recebe_a_mesma_resposta_e_nada_e_enviado(client, caixa):
    existe = client.post("/auth/forgot", json={"email": EMAIL}).get_json()
    nao_existe = client.post("/auth/forgot", json={"email": "ninguem@setho.com"}).get_json()
    assert existe == nao_existe
    assert len(caixa) == 1


def test_banco_guarda_so_o_hash_do_codigo(app, client, caixa):
    codigo = pedir_codigo(client, caixa)
    token = PasswordResetToken.query.one()
    assert codigo not in token.token_hash


def test_codigo_vale_uma_vez(client, caixa):
    codigo = pedir_codigo(client, caixa)
    assert redefinir(client, codigo).status_code == 200
    assert redefinir(client, codigo, senha="Outra@senha2").status_code == 400


def test_codigo_expirado_e_recusado(app, client, caixa):
    codigo = pedir_codigo(client, caixa)
    token = PasswordResetToken.query.one()
    token.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db.session.commit()
    assert redefinir(client, codigo).status_code == 400


def test_cinco_erros_anulam_o_codigo(client, caixa):
    codigo = pedir_codigo(client, caixa)
    errado = "000000" if codigo != "000000" else "111111"
    for _ in range(5):
        assert redefinir(client, errado).status_code == 400
    # Mesmo o código certo não vale mais: precisa pedir outro.
    assert redefinir(client, codigo).status_code == 400


def test_codigo_novo_anula_o_anterior(app, client, caixa):
    primeiro = pedir_codigo(client, caixa)
    PasswordResetToken.query.one().created_at -= timedelta(minutes=2)  # passa do intervalo de 60 s
    db.session.commit()
    segundo = pedir_codigo(client, caixa)
    if primeiro != segundo:
        assert redefinir(client, primeiro).status_code == 400
    assert redefinir(client, segundo).status_code == 200


def test_pedidos_seguidos_nao_enviam_varios_emails(client, caixa):
    for _ in range(3):
        client.post("/auth/forgot", json={"email": EMAIL})
    assert len(caixa) == 1


def test_senha_curta_e_recusada(client, caixa):
    codigo = pedir_codigo(client, caixa)
    assert redefinir(client, codigo, senha="123").status_code == 400


def test_redefinir_desconecta_os_outros_aparelhos(client, caixa):
    antigo = auth(client, EMAIL)
    assert client.get("/auth/me", headers=antigo).status_code == 200
    assert redefinir(client, pedir_codigo(client, caixa)).status_code == 200
    r = client.get("/auth/me", headers=antigo)
    assert r.status_code == 401
    assert "Entre novamente" in r.get_json()["error"]


def test_trocar_senha_no_perfil_mantem_esta_sessao_e_encerra_as_outras(client):
    este_aparelho = auth(client, EMAIL)
    outro_aparelho = auth(client, EMAIL)
    r = client.put("/auth/password", headers=este_aparelho, json={"password": "Senha@nova1"})
    assert r.status_code == 200
    novo = {"Authorization": "Bearer " + r.get_json()["access_token"]}
    assert client.get("/auth/me", headers=novo).status_code == 200
    assert client.get("/auth/me", headers=outro_aparelho).status_code == 401


def test_email_tenta_o_proximo_provedor_quando_o_primeiro_falha(monkeypatch):
    usados = []

    def gmail_fora(*_):
        usados.append("gmail")
        raise email_service.FalhaEnvio("rede bloqueada")

    monkeypatch.setattr(email_service, "PROVEDORES", {
        "gmail": gmail_fora, "brevo": lambda *_: usados.append("brevo")})
    monkeypatch.setenv("EMAIL_PROVEDORES", "gmail,brevo")
    assert email_service.enviar_email("a@b.com", "assunto", "texto") == "brevo"
    assert usados == ["gmail", "brevo"]


def test_sem_provedor_o_email_aparece_no_terminal(monkeypatch, capsys):
    monkeypatch.setenv("EMAIL_PROVEDORES", "")
    assert email_service.enviar_email("a@b.com", "assunto", "código 123456") == "terminal"
    assert "123456" in capsys.readouterr().out
