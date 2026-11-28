"""Excluir a própria conta (direito de eliminação da LGPD)."""

from documentos import novo_cpf
from models import Donation, Organization, Registration, User
from tests.conftest import auth

SENHA = "123456"


def _excluir(client, headers, senha=SENHA):
    return client.delete("/auth/me", headers=headers, json={"password": senha})


def _login(client, email):
    return client.post("/auth/login", json={"email": email, "password": SENHA}).status_code


# ---------- regras gerais ----------

def test_exige_login(client):
    assert client.delete("/auth/me", json={"password": SENHA}).status_code == 401


def test_senha_errada_nao_exclui_nada(client, app, usuario):
    assert _excluir(client, usuario, "senha-errada").status_code == 403
    assert _excluir(client, usuario, "").status_code == 403
    assert _login(client, "usuario@setho.com") == 200


# ---------- conta de voluntário / doador ----------

def test_voluntario_e_apagado_mas_a_doacao_continua_sem_nome(client, app, usuario, ids):
    client.post("/api/donations", headers=usuario, json={"org_id": ids["org_a"], "amount": 50})
    client.post(f"/api/opportunities/{ids['opp_a']['id']}/register", headers=usuario)
    client.post(f"/api/me/favorites/{ids['org_a']}", headers=usuario)
    with app.app_context():
        user_id = User.query.filter_by(email="usuario@setho.com").first().id

    r = _excluir(client, usuario)
    assert r.status_code == 200

    # A conta sumiu: não entra mais, e o token antigo deixou de valer.
    assert _login(client, "usuario@setho.com") == 401
    assert client.get("/auth/me", headers=usuario).status_code == 401
    with app.app_context():
        assert User.query.filter_by(email="usuario@setho.com").first() is None
        assert Registration.query.filter_by(user_id=user_id).count() == 0
        # A doação continua (a ONG não perde o valor), mas sem identificar ninguém.
        doacao = Donation.query.filter_by(org_id=ids["org_a"]).order_by(Donation.id.desc()).first()
        assert doacao.user_id is None and float(doacao.amount) == 50


def test_email_e_cpf_ficam_livres_para_um_novo_cadastro(client):
    documento = novo_cpf()
    dados = {"name": "Ana", "email": "ana@setho.com", "password": "Florescer2026", "city": "Recife", "state": "PE",
             "cep": "50030000", "phone": "81988880000", "role": "user", "cpf": documento}
    token = client.post("/auth/register", json=dados).get_json()["access_token"]
    _excluir(client, {"Authorization": "Bearer " + token}, "Florescer2026")
    assert client.post("/auth/register", json=dados).status_code == 201


def test_ong_continua_vendo_a_doacao_como_conta_excluida(client, usuario, ong_a, ids):
    client.post("/api/donations", headers=usuario, json={"org_id": ids["org_a"], "amount": 30})
    _excluir(client, usuario)
    recebidas = client.get("/api/ong/donations", headers=ong_a).get_json()
    assert recebidas[0]["donorName"] == "Conta excluída"


# ---------- conta de ONG ----------

def test_ong_sai_do_catalogo_e_os_dados_de_contato_somem(client, app, usuario, ong_b, ids):
    client.post("/api/donations", headers=usuario, json={"org_id": ids["org_b"], "amount": 20})
    assert _excluir(client, ong_b).status_code == 200

    # Saiu do catálogo, junto com vagas e necessidades.
    assert ids["org_b"] not in [o["id"] for o in client.get("/api/orgs").get_json()]
    assert client.get(f"/api/orgs/{ids['org_b']}").status_code == 404
    assert all(n["org"] != ids["org_b"] for n in client.get("/api/needs").get_json())
    assert all(o["org"] != ids["org_b"] for o in client.get("/api/opportunities").get_json())
    # Ninguém mais doa nem favorita.
    assert client.post("/api/donations", headers=usuario, json={"org_id": ids["org_b"], "amount": 5}).status_code == 404
    assert client.post(f"/api/me/favorites/{ids['org_b']}", headers=usuario).status_code == 404
    # Quem doou continua vendo a própria doação no histórico.
    assert any(d["org"] == ids["org_b"] for d in client.get("/api/donations/me", headers=usuario).get_json())

    with app.app_context():
        org = Organization.query.get(ids["org_b"])
        assert org.deactivated_at is not None
        assert (org.phone, org.address, org.cep, org.cnpj, org.pix_key) == (None, None, None, None, None)
        dona = User.query.get(org.user_id)
        assert dona.name == "Conta excluída" and dona.email.endswith("@setho.invalid")
        assert (dona.phone, dona.cpf, dona.cep) == (None, None, None)


def test_ong_excluida_nao_entra_mais_e_libera_email_e_cnpj(client, app, ong_b, ids):
    with app.app_context():
        cnpj = Organization.query.get(ids["org_b"]).cnpj
    _excluir(client, ong_b)
    assert _login(client, "patas@setho.com") == 401
    assert client.get("/auth/me", headers=ong_b).status_code == 401
    # O CNPJ pode ser usado num novo cadastro.
    assert client.post("/auth/cnpj-disponivel", json={"cnpj": cnpj}).status_code == 200


def test_inscricoes_nas_vagas_da_ong_ficam_encerradas(client, usuario, ong_a, ids):
    client.post(f"/api/opportunities/{ids['opp_a']['id']}/register", headers=usuario)
    _excluir(client, ong_a)
    minhas = client.get("/api/me/registrations", headers=usuario).get_json()
    assert minhas and all(r["status"] == "Encerrado" for r in minhas)


def test_equipe_que_se_exclui_perde_o_acesso(client, app):
    from app import admin
    from models import db

    with app.app_context():
        app.test_cli_runner().invoke(admin, ["usuario@setho.com"])
    headers = auth(client, "usuario@setho.com")
    _excluir(client, headers)
    assert client.get("/api/admin/pedidos", headers=headers).status_code == 401
    with app.app_context():
        assert User.query.filter_by(is_admin=True).count() == 0
        db.session.remove()
