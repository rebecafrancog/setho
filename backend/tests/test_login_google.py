"""Entrar com Google: login, ligação com conta existente, cadastro e exclusão.

O Google é simulado: trocamos a verificação da assinatura por uma função
que lê os dados de um dicionário. "credencial-<nome>" representa o token
que o botão do Google entregaria ao site.
"""

import pytest

import google_login
from models import User, db
from tests.conftest import auth

CLIENT_ID = "id-de-teste.apps.googleusercontent.com"

CONTAS = {
    "credencial-nova": {"sub": "g-100", "email": "Nova.Pessoa@gmail.com", "email_verified": True, "name": "Nova Pessoa"},
    "credencial-usuario": {"sub": "g-200", "email": "usuario@setho.com", "email_verified": True, "name": "Usuária"},
    "credencial-outra": {"sub": "g-300", "email": "outra@gmail.com", "email_verified": True, "name": "Outra"},
    "credencial-nao-verificada": {"sub": "g-400", "email": "x@exemplo.com", "email_verified": False, "name": "X"},
}


@pytest.fixture(autouse=True)
def google_simulado(monkeypatch):
    def verificar(token, _request, audience, clock_skew_in_seconds=0):
        assert audience == CLIENT_ID
        if token not in CONTAS:
            raise ValueError("assinatura inválida")
        return dict(CONTAS[token])

    monkeypatch.setattr(google_login.id_token, "verify_oauth2_token", verificar)


CADASTRO = {
    "name": "Nova Pessoa",
    "cpf": "529.982.247-25",
    "city": "João Pessoa",
    "state": "PB",
    "cep": "58055000",
    "phone": "83999998888",
    "role": "user",
}


def test_config_diz_que_o_google_esta_ativo(client):
    assert client.get("/auth/google/config").get_json() == {"enabled": True}


def test_config_desligado_sem_client_id(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    assert client.get("/auth/google/config").get_json() == {"enabled": False}
    r = client.post("/auth/google", json={"credential": "credencial-nova"})
    assert r.status_code == 400


def test_credencial_falsa_e_recusada(client):
    r = client.post("/auth/google", json={"credential": "token-inventado"})
    assert r.status_code == 400
    assert "Google" in r.get_json()["error"]


def test_email_nao_verificado_e_recusado(client):
    r = client.post("/auth/google", json={"credential": "credencial-nao-verificada"})
    assert r.status_code == 400
    assert "verificado" in r.get_json()["error"]


def test_conta_nova_pede_para_completar_cadastro(client):
    r = client.post("/auth/google", json={"credential": "credencial-nova"})
    assert r.status_code == 200
    dados = r.get_json()
    assert dados["needs_registration"] is True
    assert dados["email"] == "nova.pessoa@gmail.com"
    assert "access_token" not in dados
    assert User.query.filter_by(email="nova.pessoa@gmail.com").first() is None


def test_cadastro_com_google_cria_conta_sem_senha_e_depois_entra(client):
    r = client.post("/auth/register", json={**CADASTRO, "google_credential": "credencial-nova"})
    assert r.status_code == 201, r.get_json()
    usuario = r.get_json()["user"]
    assert usuario["email"] == "nova.pessoa@gmail.com"  # o e-mail é o do Google
    assert usuario["google"] is True and usuario["hasPassword"] is False

    conta = User.query.filter_by(email="nova.pessoa@gmail.com").first()
    assert conta.password_hash is None and conta.google_sub == "g-100"

    # Sem senha, não entra pelo formulário de e-mail e senha...
    r = client.post("/auth/login", json={"email": "nova.pessoa@gmail.com", "password": ""})
    assert r.status_code == 401
    # ...mas entra pelo Google.
    r = client.post("/auth/google", json={"credential": "credencial-nova"})
    assert r.status_code == 200 and "access_token" in r.get_json()


def test_cadastro_com_google_ignora_email_enviado_pelo_site(client):
    r = client.post("/auth/register", json={
        **CADASTRO, "email": "outro@exemplo.com", "google_credential": "credencial-nova",
    })
    assert r.status_code == 201
    assert r.get_json()["user"]["email"] == "nova.pessoa@gmail.com"


def test_cadastro_com_google_continua_validando_cpf(client):
    r = client.post("/auth/register", json={
        **CADASTRO, "cpf": "111.111.111-11", "google_credential": "credencial-nova",
    })
    assert r.status_code == 400


def test_mesma_conta_google_nao_cadastra_duas_vezes(client):
    assert client.post("/auth/register", json={**CADASTRO, "google_credential": "credencial-nova"}).status_code == 201
    r = client.post("/auth/register", json={
        **CADASTRO, "cpf": "168.995.350-09", "google_credential": "credencial-nova",
    })
    assert r.status_code == 409


def test_conta_existente_com_mesmo_email_e_ligada_ao_google(client):
    r = client.post("/auth/google", json={"credential": "credencial-usuario"})
    assert r.status_code == 200
    assert r.get_json()["user"]["email"] == "usuario@setho.com"
    conta = User.query.filter_by(email="usuario@setho.com").first()
    assert conta.google_sub == "g-200"
    # A senha antiga continua funcionando.
    auth(client, "usuario@setho.com")


def test_conta_ligada_a_outro_google_nao_e_trocada(client):
    conta = User.query.filter_by(email="usuario@setho.com").first()
    conta.google_sub = "g-999"
    db.session.commit()
    r = client.post("/auth/google", json={"credential": "credencial-usuario"})
    assert r.status_code == 409


def test_cadastro_de_ong_com_google(client):
    r = client.post("/auth/register", json={
        "name": "Responsável", "city": "João Pessoa", "state": "PB", "cep": "58055000",
        "phone": "83999997777", "role": "ong", "cnpj": "11.222.333/0001-81",
        "google_credential": "credencial-outra",
    })
    assert r.status_code == 201, r.get_json()
    assert r.get_json()["user"]["role"] == "ong"


def test_excluir_conta_google_confirma_com_google(client):
    r = client.post("/auth/register", json={**CADASTRO, "google_credential": "credencial-nova"})
    cabecalho = {"Authorization": "Bearer " + r.get_json()["access_token"]}

    # Sem senha nem Google: pede para confirmar com o Google.
    r = client.delete("/auth/me", json={"password": ""}, headers=cabecalho)
    assert r.status_code == 403 and "Google" in r.get_json()["error"]
    # Outra conta Google não serve.
    r = client.delete("/auth/me", json={"google_credential": "credencial-outra"}, headers=cabecalho)
    assert r.status_code == 403
    # A mesma conta Google confirma.
    r = client.delete("/auth/me", json={"google_credential": "credencial-nova"}, headers=cabecalho)
    assert r.status_code == 200
    assert User.query.filter_by(email="nova.pessoa@gmail.com").first() is None


def test_conta_google_pode_criar_senha_depois(client):
    r = client.post("/auth/register", json={**CADASTRO, "google_credential": "credencial-nova"})
    cabecalho = {"Authorization": "Bearer " + r.get_json()["access_token"]}
    r = client.put("/auth/password", json={"password": "Senha@Nova1"}, headers=cabecalho)
    assert r.status_code == 200
    auth(client, "nova.pessoa@gmail.com", "Senha@Nova1")
