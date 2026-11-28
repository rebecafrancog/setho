"""Nomes sem números e senhas fortes no cadastro, no perfil e na recuperação."""

import re

import pytest

from documentos import novo_cpf
from routes import auth_routes

BASE = {"email": "nova@setho.com", "password": "Florescer2026", "name": "Maria da Silva",
        "city": "Recife", "state": "PE", "cep": "50030000", "phone": "81988880000", "role": "user"}


def cadastrar(client, **mudancas):
    return client.post("/auth/register", json={**BASE, "cpf": novo_cpf(), **mudancas})


@pytest.mark.parametrize("nome", ["Maria da Silva", "D'Ávila", "Ana-Clara", "José Ângelo", "Jr. Souza"])
def test_nomes_de_verdade_sao_aceitos(client, nome):
    assert cadastrar(client, name=nome).status_code == 201


@pytest.mark.parametrize("nome", ["12345", "Maria123", "@@@", "a", "   ", "Ana_Clara"])
def test_nomes_com_numeros_ou_simbolos_sao_recusados(client, nome):
    r = cadastrar(client, name=nome)
    assert r.status_code == 400
    assert "nome" in r.get_json()["error"].lower()


def test_espacos_extras_no_nome_sao_ajustados(client):
    r = cadastrar(client, name="  Maria    da  Silva ")
    assert r.get_json()["user"]["name"] == "Maria da Silva"


def test_cidade_com_numeros_e_recusada(client):
    assert cadastrar(client, city="123").status_code == 400


@pytest.mark.parametrize("senha,motivo", [
    ("Abc123", "pelo menos 8"),            # curta
    ("abcdefgh", "letras e números"),      # sem número
    ("12345678", "letras e números"),      # sem letra
    ("senha123", "fácil de adivinhar"),    # está na lista de senhas comuns
    ("nova1234", None),                    # lembra o e-mail (nova@...), mas não é igual: aceita
])
def test_regras_da_senha(client, senha, motivo):
    r = cadastrar(client, password=senha)
    if motivo is None:
        assert r.status_code == 201
    else:
        assert r.status_code == 400
        assert motivo in r.get_json()["error"]


def test_senha_igual_ao_email_e_recusada(client):
    email = "maria2026@setho.com"
    assert cadastrar(client, email=email, password="maria2026").status_code == 400


def test_contas_antigas_com_senha_fraca_continuam_entrando(client):
    # A regra vale para senhas NOVAS; a demonstração usa 123456.
    r = client.post("/auth/login", json={"email": "usuario@setho.com", "password": "123456"})
    assert r.status_code == 200


def test_perfil_nao_aceita_nome_com_numeros(client, usuario):
    assert client.put("/auth/me", headers=usuario, json={"name": "User 2026"}).status_code == 400
    assert client.put("/auth/me", headers=usuario, json={"name": "Lucas Pereira"}).status_code == 200


def test_trocar_para_senha_fraca_e_recusado(client, usuario):
    assert client.put("/auth/password", headers=usuario, json={"password": "12345678"}).status_code == 400


def test_nome_da_ong_aceita_numeros_mas_precisa_de_letras(client, ong_a):
    assert client.put("/api/ong/profile", headers=ong_a, json={"name": "2026"}).status_code == 400
    r = client.put("/api/ong/profile", headers=ong_a, json={"name": "Associação 13 de Maio"})
    assert r.status_code == 200
    assert r.get_json()["org"]["name"] == "Associação 13 de Maio"


def test_recuperacao_recusa_senha_fraca_sem_gastar_tentativa(client, monkeypatch):
    enviados = []
    monkeypatch.setattr(auth_routes, "enviar_email", lambda para, assunto, texto, html=None: enviados.append(texto))
    client.post("/auth/forgot", json={"email": "usuario@setho.com"})
    codigo = re.search(r"\b(\d{6})\b", enviados[-1]).group(1)

    for _ in range(5):  # 5 senhas fracas não contam como erros de código
        r = client.post("/auth/reset", json={"email": "usuario@setho.com", "code": codigo, "password": "fraca"})
        assert r.status_code == 400
    r = client.post("/auth/reset", json={"email": "usuario@setho.com", "code": codigo, "password": "Florescer2026"})
    assert r.status_code == 200
