"""Validação durante o cadastro: CPF, CNPJ e e-mail válidos e livres (POST /auth/verificar-cadastro)."""

import pytest

from rotas.auth_routes import LIMITE_VERIFICACOES
from testes.documentos import novo_cnpj, novo_cpf

ROTA = "/auth/verificar-cadastro"


def verificar(client, campo, valor):
    r = client.post(ROTA, json={"campo": campo, "valor": valor})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_cpf_valido_e_livre(client):
    d = verificar(client, "cpf", novo_cpf())
    assert d == {"valido": True, "disponivel": True, "mensagem": "CPF válido e disponível.", "sugestao": None}


@pytest.mark.parametrize("cpf", ["111.111.111-11", "529.982.247-24", "123"])
def test_cpf_invalido(client, cpf):
    d = verificar(client, "cpf", cpf)
    assert d["valido"] is False and d["disponivel"] is None


def test_cpf_ja_cadastrado(client):
    usado = "39053344705"  # CPF da conta de demonstração (seed)
    d = verificar(client, "cpf", "390.533.447-05")
    assert d["valido"] is True and d["disponivel"] is False
    assert "já tem uma conta" in d["mensagem"]
    assert verificar(client, "cpf", usado)["disponivel"] is False


def test_email(client):
    assert verificar(client, "email", "nova.pessoa@exemplo.com")["disponivel"] is True
    assert verificar(client, "email", "USUARIO@setho.com")["disponivel"] is False
    assert verificar(client, "email", "sem-arroba")["valido"] is False


def test_cnpj(client, ong_a):
    assert verificar(client, "cnpj", novo_cnpj())["disponivel"] is True
    assert verificar(client, "cnpj", "11.111.111/1111-11")["valido"] is False


def test_campo_desconhecido(client):
    assert client.post(ROTA, json={"campo": "telefone", "valor": "1"}).status_code == 400


def test_limite_de_consultas(client):
    for _ in range(LIMITE_VERIFICACOES):
        assert client.post(ROTA, json={"campo": "email", "valor": "a@b.com"}).status_code == 200
    r = client.post(ROTA, json={"campo": "email", "valor": "a@b.com"})
    assert r.status_code == 429
