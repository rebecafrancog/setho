"""Estado, CEP e WhatsApp no cadastro de usuários e ONGs."""

import pytest

from documentos import novo_cnpj, novo_cpf


NOVO = {"name": "Nova", "email": "nova@setho.com", "password": "Florescer2026", "city": "Recife",
        "state": "pe", "cep": "50030-000", "phone": "(81) 98888-0000", "role": "user",
        "cpf": novo_cpf()}


def test_cadastro_guarda_so_numeros_e_estado_em_maiusculas(client):
    r = client.post("/auth/register", json=NOVO)
    assert r.status_code == 201
    user = r.get_json()["user"]
    assert (user["state"], user["cep"], user["phone"]) == ("PE", "50030000", "81988880000")


@pytest.mark.parametrize("campo", ["state", "cep", "phone"])
def test_cadastro_exige_estado_cep_e_whatsapp(client, campo):
    dados = {k: v for k, v in NOVO.items() if k != campo}
    assert client.post("/auth/register", json=dados).status_code == 400


@pytest.mark.parametrize("campo,valor", [
    ("state", "XX"), ("cep", "123"), ("phone", "9999-0000"), ("phone", "(01) 99999-0000"),
])
def test_cadastro_recusa_valores_invalidos(client, campo, valor):
    r = client.post("/auth/register", json={**NOVO, campo: valor})
    assert r.status_code == 400
    assert r.get_json()["error"]


def test_whatsapp_aceita_codigo_do_pais(client):
    r = client.post("/auth/register", json={**NOVO, "phone": "+55 81 98888-0000"})
    assert r.get_json()["user"]["phone"] == "81988880000"


def test_usuario_atualiza_endereco_e_whatsapp(client, usuario):
    r = client.put("/auth/me", headers=usuario, json={"state": "SP", "cep": "01001-000", "phone": "11 91234-5678"})
    assert r.status_code == 200
    assert (r.get_json()["state"], r.get_json()["phone"]) == ("SP", "11912345678")
    assert client.put("/auth/me", headers=usuario, json={"cep": "abc"}).status_code == 400


def test_ong_publica_whatsapp_e_cep(client):
    org = next(o for o in client.get("/api/orgs").get_json() if o["name"] == "Instituto Raízes do Amanhã")
    assert (org["phone"], org["cep"], org["state"]) == ("83999990001", "58055000", "PB")


def test_ong_edita_dados_com_validacao(client, ong_a):
    assert client.put("/api/ong/profile", headers=ong_a, json={"phone": "123"}).status_code == 400
    r = client.put("/api/ong/profile", headers=ong_a, json={"phone": "(83) 3222-1111", "state": "pb"})
    assert r.status_code == 200
    assert (r.get_json()["org"]["phone"], r.get_json()["org"]["state"]) == ("8332221111", "PB")


def test_cadastro_de_ong_exige_dados_de_contato(client):
    documento = novo_cnpj()
    conta = {**NOVO, "email": "nova.ong@setho.com", "role": "ong", "cnpj": documento}
    token = client.post("/auth/register", json=conta).get_json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    perfil = {"name": "ONG Nova", "city": "Recife", "category": "Outras", "description": "Ajuda.",
              "state": "PE", "cep": "50030000", "phone": "81988880000", "cnpj": documento}
    sem_whatsapp = {k: v for k, v in perfil.items() if k != "phone"}
    assert client.post("/api/ong/profile", headers=headers, json=sem_whatsapp).status_code == 400
    assert client.post("/api/ong/profile", headers=headers, json=perfil).status_code == 201


def test_whatsapp_do_voluntario_so_aparece_para_a_ong_da_vaga(client, usuario, ong_a, ong_b, ids):
    client.post(f"/api/opportunities/{ids['opp_a']['id']}/register", headers=usuario)
    inscritos_a = client.get("/api/ong/registrations", headers=ong_a).get_json()
    assert inscritos_a and inscritos_a[0]["phone"] == "83988880001"
    # A ONG B não vê inscrições (nem telefones) das vagas da ONG A.
    assert client.get("/api/ong/registrations", headers=ong_b).get_json() == []
    # E o telefone de usuários não aparece em nenhuma listagem pública.
    publico = str([client.get(r).get_json() for r in ("/api/orgs", "/api/opportunities", "/api/needs")])
    assert "83988880001" not in publico


def test_principais_necessidades_sao_salvas_e_publicadas(client):
    documento = novo_cnpj()
    conta = {**NOVO, "email": "outra.ong@setho.com", "role": "ong", "cnpj": documento}
    token = client.post("/auth/register", json=conta).get_json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    perfil = {"name": "ONG Necessidades", "city": "Recife", "category": "Outras", "description": "Ajuda.",
              "state": "PE", "cep": "50030000", "phone": "81988880000", "cnpj": documento,
              "mainNeeds": "- Cestas básicas\n- Voluntários aos sábados"}
    assert client.post("/api/ong/profile", headers=headers, json=perfil).status_code == 201
    org = next(o for o in client.get("/api/orgs").get_json() if o["name"] == "ONG Necessidades")
    assert org["mainNeeds"] == "- Cestas básicas\n- Voluntários aos sábados"


def test_ong_edita_principais_necessidades(client, ong_a):
    r = client.put("/api/ong/profile", headers=ong_a, json={"mainNeeds": "- Livros infantis"})
    assert r.get_json()["org"]["mainNeeds"] == "- Livros infantis"


def test_ongs_de_demonstracao_tem_principais_necessidades(client):
    assert all(o["mainNeeds"] for o in client.get("/api/orgs").get_json())
