"""Nome da ONG: sem números, com pelo menos 2 letras."""

import pytest

from testes.documentos import novo_cnpj
from validacao import DadoInvalido, nome_organizacao


@pytest.mark.parametrize("nome", ["ONG Pix", "Amigos & Vizinhos", "Casa (Lar) São José", "  Patas   Solidárias "])
def test_nomes_de_ong_validos(nome):
    assert nome_organizacao(nome) == " ".join(nome.split())


@pytest.mark.parametrize("nome", ["Casa 21", "ONG 2.0", "123", "", "A"])
def test_nomes_de_ong_invalidos(nome):
    with pytest.raises(DadoInvalido):
        nome_organizacao(nome)


def _ong_sem_perfil(client):
    documento = novo_cnpj()
    conta = {"name": "Responsável", "email": "nome.ong@setho.com", "password": "Senha@123", "city": "Recife",
             "state": "PE", "cep": "50030000", "phone": "81988880000", "role": "ong", "cnpj": documento}
    token = client.post("/auth/register", json=conta).get_json()["access_token"]
    perfil = {"city": "Recife", "category": "Outras", "description": "Ajuda.", "state": "PE",
              "cep": "50030000", "phone": "81988880000", "cnpj": documento}
    return {"Authorization": "Bearer " + token}, perfil


def test_cadastro_de_ong_recusa_nome_com_numero(client):
    headers, perfil = _ong_sem_perfil(client)
    r = client.post("/api/ong/profile", headers=headers, json={**perfil, "name": "Casa 21"})
    assert r.status_code == 400
    assert "números" in r.get_json()["error"]


def test_cadastro_de_ong_com_nome_valido(client):
    headers, perfil = _ong_sem_perfil(client)
    r = client.post("/api/ong/profile", headers=headers, json={**perfil, "name": "Casa  do Bem"})
    assert r.status_code == 201
    assert r.get_json()["org"]["name"] == "Casa do Bem"


def test_editar_ong_recusa_nome_com_numero(client, ong_a):
    r = client.put("/api/ong/profile", headers=ong_a, json={"name": "Instituto 2"})
    assert r.status_code == 400


def test_editar_ong_sem_mudar_o_nome_continua_funcionando(client, ong_a):
    nome = client.get("/api/ong/profile", headers=ong_a).get_json()["name"]
    r = client.put("/api/ong/profile", headers=ong_a, json={"name": nome, "district": "Centro"})
    assert r.status_code == 200
