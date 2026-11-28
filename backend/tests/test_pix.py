"""Chave Pix da ONG: validação, padronização e publicação no perfil."""

import pytest

from documentos import novo_cnpj
from validacao import DadoInvalido, chave_pix


@pytest.mark.parametrize("digitado,guardado", [
    ("529.982.247-25", "52998224725"),                       # CPF
    ("11.222.333/0001-81", "11222333000181"),                # CNPJ
    ("  Doacoes@ONG.org.br ", "doacoes@ong.org.br"),         # e-mail
    ("+55 (83) 99999-0000", "+5583999990000"),               # celular com +55
    ("(83) 99999-0000", "+5583999990000"),                   # celular com DDD entre parênteses
    ("123E4567-E89B-12D3-A456-426614174000", "123e4567-e89b-12d3-a456-426614174000"),  # aleatória
])
def test_chave_pix_aceita_os_formatos_do_banco_central(digitado, guardado):
    assert chave_pix(digitado) == guardado


@pytest.mark.parametrize("vazio", [None, "", "   "])
def test_chave_pix_vazia_vira_none(vazio):
    assert chave_pix(vazio) is None


@pytest.mark.parametrize("invalida", [
    "529.982.247-26",        # CPF com dígito verificador errado
    "111.111.111-11",        # CPF com números repetidos
    "11.222.333/0001-82",    # CNPJ com dígito verificador errado
    "doacoes@ong",           # e-mail sem domínio completo
    "+55 99999-0000",        # celular sem DDD
    "minha-chave",           # texto qualquer
    "12345",                 # poucos números
])
def test_chave_pix_recusa_valores_invalidos(invalida):
    with pytest.raises(DadoInvalido):
        chave_pix(invalida)


def test_cpf_invalido_sugere_formato_de_celular():
    # 83999990000 não é um CPF válido: provavelmente é um celular sem o +55.
    with pytest.raises(DadoInvalido, match=r"\+55"):
        chave_pix("83999990000")


def test_ong_cadastra_edita_e_remove_a_chave_pix(client, ong_a):
    r = client.put("/api/ong/profile", headers=ong_a, json={"pixKey": "11.222.333/0001-81"})
    assert r.status_code == 200
    assert r.get_json()["org"]["pixKey"] == "11222333000181"

    # A chave aparece no perfil público, para a tela de doação gerar o Pix.
    org_id = r.get_json()["org"]["id"]
    publica = next(o for o in client.get("/api/orgs").get_json() if o["id"] == org_id)
    assert publica["pixKey"] == "11222333000181"

    assert client.put("/api/ong/profile", headers=ong_a, json={"pixKey": "abc"}).status_code == 400
    r = client.put("/api/ong/profile", headers=ong_a, json={"pixKey": ""})
    assert r.get_json()["org"]["pixKey"] is None


def test_cadastro_de_ong_com_chave_pix(client):
    documento = novo_cnpj()
    conta = {"name": "Nova", "email": "pix.ong@setho.com", "password": "Florescer2026", "city": "Recife",
             "state": "PE", "cep": "50030000", "phone": "81988880000", "role": "ong", "cnpj": documento}
    token = client.post("/auth/register", json=conta).get_json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    perfil = {"name": "ONG Pix", "city": "Recife", "category": "Outras", "description": "Ajuda.",
              "state": "PE", "cep": "50030000", "phone": "81988880000", "pixKey": "doacoes@ong.org.br",
              "cnpj": documento}
    r = client.post("/api/ong/profile", headers=headers, json=perfil)
    assert r.status_code == 201
    assert r.get_json()["org"]["pixKey"] == "doacoes@ong.org.br"
