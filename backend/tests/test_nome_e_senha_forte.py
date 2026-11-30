"""Nome só com letras e senha forte (letra, número e caractere especial)."""

import pytest

from tests.conftest import auth
from validacao import DadoInvalido, nome_pessoa, senha_forte

CADASTRO = {
    "name": "Maria D'Ávila", "email": "maria@exemplo.com", "password": "Senha@123",
    "city": "Recife", "state": "PE", "cep": "50030000", "phone": "81988887777",
    "role": "user", "cpf": "529.982.247-25",
}


@pytest.mark.parametrize("nome", ["Ana", "Maria D'Ávila", "Ana-Luísa Souza", "J. Silva", "  João   Pedro  "])
def test_nomes_validos(nome):
    assert nome_pessoa(nome) == " ".join(nome.split())


@pytest.mark.parametrize("nome", ["Ana2", "123", "Maria @ Silva", "J", "", "Ana_Souza"])
def test_nomes_invalidos(nome):
    with pytest.raises(DadoInvalido):
        nome_pessoa(nome)


@pytest.mark.parametrize("senha", ["Senha@123", "abc123!@", "minha senha 1#"])
def test_senhas_fortes(senha):
    assert senha_forte(senha) == senha


@pytest.mark.parametrize("senha, falta", [
    ("123456", "uma letra"),
    ("senha123", "caractere especial"),
    ("Senha@@@", "um número"),
    ("Ab1!", "8 caracteres"),
])
def test_senhas_fracas_explicam_o_que_falta(senha, falta):
    with pytest.raises(DadoInvalido) as erro:
        senha_forte(senha)
    assert falta in str(erro.value)


def test_cadastro_recusa_nome_com_numero(client):
    r = client.post("/auth/register", json={**CADASTRO, "name": "Maria 2"})
    assert r.status_code == 400
    assert "números" in r.get_json()["error"]


def test_cadastro_recusa_senha_fraca(client):
    r = client.post("/auth/register", json={**CADASTRO, "password": "123456"})
    assert r.status_code == 400
    assert "A senha precisa ter" in r.get_json()["error"]


def test_cadastro_com_nome_e_senha_validos(client):
    r = client.post("/auth/register", json={**CADASTRO, "name": "  Maria   D'Ávila "})
    assert r.status_code == 201, r.get_json()
    assert r.get_json()["user"]["name"] == "Maria D'Ávila"


def test_editar_perfil_recusa_nome_com_numero(client, usuario):
    r = client.put("/auth/me", headers=usuario, json={"name": "Lucas 123"})
    assert r.status_code == 400


def test_trocar_senha_exige_senha_forte(client, usuario):
    assert client.put("/auth/password", headers=usuario, json={"password": "abcdefgh"}).status_code == 400
    assert client.put("/auth/password", headers=usuario, json={"password": "Nova#Senha9"}).status_code == 200
    auth(client, "usuario@setho.com", "Nova#Senha9")


def test_conta_antiga_com_senha_simples_continua_entrando(client):
    # As contas de demonstração usam 123456: o login não muda.
    auth(client, "usuario@setho.com", "123456")
