"""CPF para conta de voluntário e CNPJ para conta de ONG.

Cada tipo de conta usa o seu documento, com os dígitos verificadores certos,
e o mesmo documento não pode ser usado em dois cadastros.
"""

import pytest

from documentos import com_mascara_cnpj, com_mascara_cpf, novo_cnpj, novo_cpf
from models import Organization, User, db
from validacao import DadoInvalido, cnpj, cpf

BASE = {"name": "Nova Pessoa", "password": "Florescer2026", "city": "Recife", "state": "PE",
        "cep": "50030-000", "phone": "(81) 98888-0000"}


def _usuario(email, documento):
    return {**BASE, "email": email, "role": "user", "cpf": documento}


def _ong(email, documento):
    return {**BASE, "email": email, "role": "ong", "cnpj": documento}


# ---------- validação dos números ----------

def test_cpf_e_cnpj_validos_ficam_so_com_numeros():
    assert cpf("529.982.247-25") == "52998224725"
    assert cnpj("11.222.333/0001-81") == "11222333000181"


@pytest.mark.parametrize("invalido", ["", "123", "529.982.247-26", "111.111.111-11", "5299822472a"])
def test_cpf_invalido_e_recusado(invalido):
    with pytest.raises(DadoInvalido):
        cpf(invalido)


@pytest.mark.parametrize("invalido", ["", "123", "11.222.333/0001-82", "00.000.000/0000-00"])
def test_cnpj_invalido_e_recusado(invalido):
    with pytest.raises(DadoInvalido):
        cnpj(invalido)


# ---------- conta de voluntário: CPF ----------

def test_voluntario_cadastra_com_cpf_e_so_ve_ele_mascarado(client, app):
    documento = novo_cpf()
    r = client.post("/auth/register", json=_usuario("bia@setho.com", com_mascara_cpf(documento)))
    assert r.status_code == 201
    user = r.get_json()["user"]
    assert user["cpfMascarado"] == f"***.***.{documento[6:9]}-{documento[9:]}"
    assert documento not in str(r.get_json())  # o número completo nunca sai pela API
    with app.app_context():
        assert User.query.filter_by(email="bia@setho.com").first().cpf == documento


def test_voluntario_sem_cpf_ou_com_cpf_invalido_e_recusado(client):
    sem = {k: v for k, v in _usuario("a@setho.com", "").items() if k != "cpf"}
    assert client.post("/auth/register", json=sem).status_code == 400
    r = client.post("/auth/register", json=_usuario("b@setho.com", "529.982.247-26"))
    assert r.status_code == 400
    assert "CPF" in r.get_json()["error"]


def test_mesmo_cpf_nao_cria_duas_contas(client):
    documento = novo_cpf()
    assert client.post("/auth/register", json=_usuario("um@setho.com", documento)).status_code == 201
    r = client.post("/auth/register", json=_usuario("dois@setho.com", com_mascara_cpf(documento)))
    assert r.status_code == 409
    assert "CPF" in r.get_json()["error"]


def test_cpf_nao_pode_ser_trocado_depois(client, app):
    documento = novo_cpf()
    token = client.post("/auth/register", json=_usuario("fixo@setho.com", documento)).get_json()["access_token"]
    client.put("/auth/me", headers={"Authorization": "Bearer " + token}, json={"cpf": novo_cpf()})
    with app.app_context():
        assert User.query.filter_by(email="fixo@setho.com").first().cpf == documento


# ---------- conta de ONG: CNPJ ----------

def test_ong_sem_cnpj_ou_com_cnpj_invalido_e_recusada(client):
    sem = {k: v for k, v in _ong("o1@setho.com", "").items() if k != "cnpj"}
    assert client.post("/auth/register", json=sem).status_code == 400
    r = client.post("/auth/register", json=_ong("o2@setho.com", "11.222.333/0001-82"))
    assert r.status_code == 400
    assert "CNPJ" in r.get_json()["error"]


def test_ong_nao_precisa_de_cpf(client):
    assert client.post("/auth/register", json=_ong("o3@setho.com", novo_cnpj())).status_code == 201


def test_cnpj_ja_usado_nao_cria_conta_de_ong(client, app):
    # O CNPJ do Instituto Raízes do Amanhã (dados de demonstração).
    with app.app_context():
        usado = Organization.query.filter_by(name="Instituto Raízes do Amanhã").first().cnpj
    r = client.post("/auth/register", json=_ong("o4@setho.com", com_mascara_cnpj(usado)))
    assert r.status_code == 409
    # E nenhuma conta foi criada pela metade.
    with app.app_context():
        assert User.query.filter_by(email="o4@setho.com").first() is None


def test_conferencia_do_cnpj_na_etapa_1(client, app):
    livre = novo_cnpj()
    r = client.post("/auth/cnpj-disponivel", json={"cnpj": com_mascara_cnpj(livre)})
    assert r.status_code == 200 and r.get_json()["cnpj"] == livre
    assert client.post("/auth/cnpj-disponivel", json={"cnpj": "11.222.333/0001-82"}).status_code == 400
    with app.app_context():
        usado = Organization.query.first().cnpj
    assert client.post("/auth/cnpj-disponivel", json={"cnpj": usado}).status_code == 409


def test_perfil_da_ong_recusa_cnpj_repetido(client, app):
    documento = novo_cnpj()
    token = client.post("/auth/register", json=_ong("o5@setho.com", documento)).get_json()["access_token"]
    with app.app_context():
        usado = Organization.query.first().cnpj
    perfil = {"name": "ONG Cópia", "city": "Recife", "category": "Outras", "description": "Ajuda.",
              "state": "PE", "cep": "50030000", "phone": "81988880000", "cnpj": usado}
    headers = {"Authorization": "Bearer " + token}
    assert client.post("/api/ong/profile", headers=headers, json=perfil).status_code == 409
    assert client.post("/api/ong/profile", headers=headers, json={**perfil, "cnpj": documento}).status_code == 201


def test_editar_ong_confere_cnpj_novo_mas_aceita_o_antigo(client, app, ong_a, ong_b):
    # Simula uma ONG antiga, com um CNPJ gravado antes da regra (inválido).
    with app.app_context():
        org = Organization.query.filter_by(name="Instituto Raízes do Amanhã").first()
        org.cnpj = "12345678000190"
        db.session.commit()
        cnpj_b = Organization.query.filter_by(name="Patas Solidárias").first().cnpj
    # Reenviar o mesmo CNPJ (como faz o formulário de edição) continua funcionando.
    r = client.put("/api/ong/profile", headers=ong_a, json={"cnpj": "12.345.678/0001-90", "name": "Raízes"})
    assert r.status_code == 200
    # Trocar por um CNPJ inválido ou já usado por outra ONG, não.
    assert client.put("/api/ong/profile", headers=ong_a, json={"cnpj": "11.222.333/0001-82"}).status_code == 400
    assert client.put("/api/ong/profile", headers=ong_a, json={"cnpj": cnpj_b}).status_code == 409
