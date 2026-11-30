"""Fluxos principais da API: autenticação, catálogo, doação, voluntariado."""

from documentos import novo_cpf

from conftest import SENHA


def test_seed_e_idempotente(app, client):
    import seed
    antes = len(client.get("/api/orgs").get_json())
    seed.popular()
    assert len(client.get("/api/orgs").get_json()) == antes == 3


def test_login_valido_devolve_token_e_dados(client):
    r = client.post("/auth/login", json={"email": "usuario@setho.com", "password": SENHA})
    assert r.status_code == 200
    assert r.get_json()["user"]["role"] == "user"
    assert "password_hash" not in r.get_json()["user"]


def test_login_com_senha_errada_e_recusado(client):
    r = client.post("/auth/login", json={"email": "usuario@setho.com", "password": "errada"})
    assert r.status_code == 401


def test_rota_protegida_sem_token_e_recusada(client):
    assert client.get("/auth/me").status_code == 401


def test_cadastro_e_email_duplicado(client):
    dados = {"name": "Nova", "email": "nova@teste.com", "password": "Segura@123", "city": "Recife",
             "state": "PE", "cep": "50030-000", "phone": "(81) 98888-0000", "role": "user",
             "cpf": novo_cpf()}
    assert client.post("/auth/register", json=dados).status_code == 201
    assert client.post("/auth/register", json=dados).status_code == 409


def test_doacao_soma_valores_em_centavos_exatos(client, usuario, ids):
    """Com Float, 1.10 + 2.20 viraria 3.3000000000000003. Com Numeric fica exato."""
    need = ids["need_a"]
    for valor in ("1.10", "2.20"):
        r = client.post("/api/donations", headers=usuario, json={
            "org_id": need["org"], "amount": valor, "target_id": need["id"], "target_kind": "need"})
        assert r.status_code == 201
    depois = client.get(f"/api/needs/{need['id']}").get_json()["raised"]
    assert depois == round(need["raised"] + 3.30, 2)
    assert client.get("/api/donations/me", headers=usuario).get_json()[0]["amount"] == 2.2


def test_doacao_com_valor_invalido_e_recusada_sem_erro_500(client, usuario, ids):
    for valor in ("nan", "inf", "abc", 0, -5, 1e12):
        r = client.post("/api/donations", headers=usuario, json={"org_id": ids["org_a"], "amount": valor})
        assert r.status_code == 400, valor


def test_ong_nao_pode_doar(client, ong_a, ids):
    r = client.post("/api/donations", headers=ong_a, json={"org_id": ids["org_b"], "amount": 10})
    assert r.status_code == 403


def test_inscricao_em_vaga_reduz_vagas_e_nao_duplica(client, usuario, ids):
    opp = ids["opp_a"]
    assert client.post(f"/api/opportunities/{opp['id']}/register", headers=usuario).status_code == 201
    assert client.post(f"/api/opportunities/{opp['id']}/register", headers=usuario).status_code == 400
    assert client.get(f"/api/opportunities/{opp['id']}").get_json()["available_slots"] == opp["slots"] - 1


def test_notificacoes_sao_geradas_pelo_backend(client, usuario, ids):
    client.post(f"/api/opportunities/{ids['opp_a']['id']}/register", headers=usuario)
    textos = [n["text"] for n in client.get("/api/me/notifications", headers=usuario).get_json()]
    assert any("Voluntariado confirmado" in t for t in textos)


def test_favoritar_e_desfavoritar(client, usuario, ids):
    assert client.post(f"/api/me/favorites/{ids['org_a']}", headers=usuario).status_code == 201
    assert len(client.get("/api/me/favorites", headers=usuario).get_json()) == 1
    client.delete(f"/api/me/favorites/{ids['org_a']}", headers=usuario)
    assert client.get("/api/me/favorites", headers=usuario).get_json() == []


def test_ong_cria_necessidade_com_meta_decimal(client, ong_a):
    r = client.post("/api/ong/needs", headers=ong_a, json={
        "title": "Teste", "description": "d", "goal": "1234.56", "category": "Educação", "deadline": "2030-01-01"})
    assert r.status_code == 201
    assert r.get_json()["need"]["goal"] == 1234.56
