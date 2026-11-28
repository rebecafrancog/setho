"""Selo "Apoiador SETHO": pedido pela pessoa e aprovação pela equipe."""

import pytest

from app import admin
from documentos import novo_cpf
from models import User, db
from tests.conftest import auth


@pytest.fixture()
def equipe(client, app):
    """Uma conta da equipe SETHO (is_admin), criada como no site."""
    client.post("/auth/register", json={
        "name": "Equipe SETHO", "email": "equipe@setho.com", "password": "Florescer2026", "role": "user",
        "city": "João Pessoa", "state": "PB", "cep": "58010000", "phone": "83977770000", "cpf": novo_cpf(),
    })
    resultado = app.test_cli_runner().invoke(admin, ["equipe@setho.com"])
    assert "agora faz parte da equipe" in resultado.output
    return auth(client, "equipe@setho.com", "Florescer2026")


@pytest.fixture()
def patas(client):
    """Patas Solidárias: ONG de demonstração SEM o selo."""
    return auth(client, "patas@setho.com")


def _textos(client, headers):
    return [n["text"] for n in client.get("/api/me/notifications", headers=headers).get_json()]


def _me(client, headers):
    return client.get("/auth/me", headers=headers).get_json()


# ---------- pedido da pessoa ----------

def test_pedido_exige_login_e_email_valido(client, patas):
    assert client.post("/api/apoio/pedido", json={"email": "a@b.com"}).status_code == 401
    assert client.post("/api/apoio/pedido", headers=patas, json={"email": "nao-e-email"}).status_code == 400


def test_pedido_fica_pendente_e_nao_repete(client, patas):
    assert client.get("/api/apoio/pedido", headers=patas).get_json() is None
    r = client.post("/api/apoio/pedido", headers=patas, json={"email": " Patas@Apoia.com "})
    assert r.status_code == 201
    assert client.get("/api/apoio/pedido", headers=patas).get_json()["status"] == "pendente"
    assert client.get("/api/apoio/pedido", headers=patas).get_json()["apoiaEmail"] == "patas@apoia.com"
    assert client.post("/api/apoio/pedido", headers=patas, json={"email": "outro@apoia.com"}).status_code == 409


def test_quem_ja_tem_o_selo_nao_pede_de_novo(client, usuario):
    assert _me(client, usuario)["supporter"] is True  # usuário de demonstração
    assert client.post("/api/apoio/pedido", headers=usuario, json={"email": "x@apoia.com"}).status_code == 400


# ---------- só a equipe ----------

@pytest.mark.parametrize("rota,metodo", [
    ("/api/admin/pedidos", "get"),
    ("/api/admin/pedidos/1", "put"),
    ("/api/admin/contas?busca=setho", "get"),
    ("/api/admin/contas/1/selo", "put"),
])
def test_area_da_equipe_e_fechada_para_os_outros(client, usuario, ong_a, rota, metodo):
    for headers in (usuario, ong_a):
        assert getattr(client, metodo)(rota, headers=headers, json={}).status_code == 403
    assert getattr(client, metodo)(rota, json={}).status_code == 401


def test_equipe_aprova_pedido_e_a_pessoa_ganha_o_selo(client, equipe, patas):
    client.post("/api/apoio/pedido", headers=patas, json={"email": "patas@apoia.com"})
    pedidos = client.get("/api/admin/pedidos", headers=equipe).get_json()
    assert len(pedidos) == 1
    assert pedidos[0]["account"]["name"] == "Patas Solidárias"
    assert pedidos[0]["account"]["role"] == "ong"

    r = client.put(f"/api/admin/pedidos/{pedidos[0]['id']}", headers=equipe, json={"status": "aprovado"})
    assert r.status_code == 200
    assert _me(client, patas)["supporter"] is True
    assert any("selo Apoiador SETHO" in t for t in _textos(client, patas))
    # O selo aparece na página pública da ONG.
    org = next(o for o in client.get("/api/orgs").get_json() if o["name"] == "Patas Solidárias")
    assert org["supporter"] is True
    # Um pedido só é analisado uma vez, e sai da lista de pendentes.
    again = client.put(f"/api/admin/pedidos/{pedidos[0]['id']}", headers=equipe, json={"status": "recusado"})
    assert again.status_code == 409
    assert client.get("/api/admin/pedidos", headers=equipe).get_json() == []


def test_equipe_recusa_pedido_e_a_pessoa_e_avisada(client, equipe, patas):
    pedido = client.post("/api/apoio/pedido", headers=patas, json={"email": "patas@apoia.com"}).get_json()
    assert client.put(f"/api/admin/pedidos/{pedido['id']}", headers=equipe, json={"status": "talvez"}).status_code == 400
    client.put(f"/api/admin/pedidos/{pedido['id']}", headers=equipe, json={"status": "recusado"})
    assert _me(client, patas)["supporter"] is False
    assert any("Não encontramos o seu apoio" in t for t in _textos(client, patas))
    # Depois de recusado, pode fazer um novo pedido.
    assert client.post("/api/apoio/pedido", headers=patas, json={"email": "certo@apoia.com"}).status_code == 201


def test_equipe_busca_conta_e_da_ou_tira_o_selo(client, equipe, patas):
    assert client.get("/api/admin/contas?busca=pa", headers=equipe).status_code == 400
    contas = client.get("/api/admin/contas?busca=Patas", headers=equipe).get_json()
    conta = next(c for c in contas if c["email"] == "patas@setho.com")
    assert conta["supporter"] is False

    client.post("/api/apoio/pedido", headers=patas, json={"email": "patas@apoia.com"})
    r = client.put(f"/api/admin/contas/{conta['id']}/selo", headers=equipe, json={"supporter": True})
    assert r.get_json()["supporter"] is True
    # O pedido pendente da conta foi resolvido junto.
    assert client.get("/api/apoio/pedido", headers=patas).get_json()["status"] == "aprovado"

    r = client.put(f"/api/admin/contas/{conta['id']}/selo", headers=equipe, json={"supporter": False})
    assert r.get_json()["supporter"] is False
    assert client.put(f"/api/admin/contas/{conta['id']}/selo", headers=equipe, json={"supporter": "sim"}).status_code == 400


def test_quem_sai_da_equipe_perde_o_acesso_na_hora(client, app, equipe):
    assert client.get("/api/admin/pedidos", headers=equipe).status_code == 200
    app.test_cli_runner().invoke(admin, ["equipe@setho.com", "--remover"])
    # O mesmo token, que ainda não venceu, já não abre a área da equipe.
    assert client.get("/api/admin/pedidos", headers=equipe).status_code == 403


def test_comando_admin_avisa_email_inexistente(app):
    resultado = app.test_cli_runner().invoke(admin, ["ninguem@setho.com"])
    assert resultado.exit_code != 0
    assert "Nenhuma conta" in resultado.output


def test_conta_mostra_se_e_da_equipe(client, app, equipe, usuario):
    assert _me(client, equipe)["isAdmin"] is True
    assert _me(client, usuario)["isAdmin"] is False
    with app.app_context():
        assert User.query.filter_by(email="equipe@setho.com").first().is_admin is True
        db.session.remove()
