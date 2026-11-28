"""Selo "Apoiador SETHO": contas (usuários e ONGs) que apoiaram a plataforma."""

from app import apoiador
from documentos import novo_cpf
from tests.conftest import auth


def _orgs(client):
    return {o["name"]: o for o in client.get("/api/orgs").get_json()}


def _me(client, headers):
    return client.get("/auth/me", headers=headers).get_json()


def test_selo_da_ong_aparece_na_listagem_publica(client):
    orgs = _orgs(client)
    assert orgs["Instituto Raízes do Amanhã"]["supporter"] is True
    assert orgs["Patas Solidárias"]["supporter"] is False


def test_selo_do_usuario_aparece_no_perfil(client, usuario, ong_b):
    assert _me(client, usuario)["supporter"] is True
    assert _me(client, ong_b)["supporter"] is False


def test_ong_ve_o_selo_do_voluntario_inscrito(client, usuario, ong_a, ids):
    client.post(f"/api/opportunities/{ids['opp_a']['id']}/register", headers=usuario)
    inscritos = client.get("/api/ong/registrations", headers=ong_a).get_json()
    assert inscritos and all(r["supporter"] is True for r in inscritos)


def test_ninguem_se_da_o_selo_pela_api(client, ong_b):
    client.put("/auth/me", headers=ong_b, json={"supporter": True})
    client.put("/api/ong/profile", headers=ong_b, json={"supporter": True})
    assert _me(client, ong_b)["supporter"] is False
    assert _orgs(client)["Patas Solidárias"]["supporter"] is False

    r = client.post("/auth/register", json={
        "name": "Nova", "email": "nova@setho.com", "password": "Florescer2026",
        "city": "Recife", "state": "PE", "cep": "50030000", "phone": "81988880000",
        "role": "user", "supporter": True, "cpf": novo_cpf()})
    assert r.get_json()["user"]["supporter"] is False


def test_comando_da_e_tira_o_selo_de_ong(app, client):
    cli = app.test_cli_runner()

    r = cli.invoke(apoiador, ["PATAS@setho.com"])  # e-mail sem diferenciar maiúsculas
    assert r.exit_code == 0, r.output
    assert _orgs(client)["Patas Solidárias"]["supporter"] is True

    r = cli.invoke(apoiador, ["patas@setho.com", "--remover"])
    assert r.exit_code == 0, r.output
    assert _orgs(client)["Patas Solidárias"]["supporter"] is False


def test_comando_da_e_tira_o_selo_de_usuario(app, client):
    cli = app.test_cli_runner()
    headers = auth(client, "usuario@setho.com")

    assert cli.invoke(apoiador, ["usuario@setho.com", "--remover"]).exit_code == 0
    assert _me(client, headers)["supporter"] is False
    assert cli.invoke(apoiador, ["usuario@setho.com"]).exit_code == 0
    assert _me(client, headers)["supporter"] is True


def test_comando_recusa_email_inexistente(app):
    assert app.test_cli_runner().invoke(apoiador, ["ninguem@setho.com"]).exit_code != 0
