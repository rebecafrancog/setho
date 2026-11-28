"""Isolamento de dados entre ONGs, permissões e segurança.

As 6 falhas encontradas na auditoria de 10/11 começaram aqui como testes
"xfail" (falha esperada). Foram corrigidas em 15/11 e viraram testes normais:
se alguma voltar a acontecer, o teste correspondente falha.
"""

import pytest


# ---------- Isolamento entre ONGs (deve passar) ----------

def test_ong_nao_edita_nem_apaga_necessidade_de_outra(client, ong_a, ids):
    need_b = ids["need_b"]["id"]
    assert client.put(f"/api/ong/needs/{need_b}", headers=ong_a, json={"title": "x"}).status_code == 404
    assert client.delete(f"/api/ong/needs/{need_b}", headers=ong_a).status_code == 404


def test_ong_nao_edita_vaga_de_outra(client, ong_a, ids):
    r = client.put(f"/api/ong/opportunities/{ids['opp_b']['id']}", headers=ong_a, json={"slots": 1})
    assert r.status_code == 404


def test_ong_nao_altera_inscricao_de_outra(client, usuario, ong_a, ids):
    client.post(f"/api/opportunities/{ids['opp_b']['id']}/register", headers=usuario)
    inscricao = client.get("/api/me/registrations", headers=usuario).get_json()[0]
    r = client.put(f"/api/ong/registrations/{inscricao['id']}", headers=ong_a, json={"status": "Encerrado"})
    assert r.status_code == 404


def test_ong_so_ve_as_proprias_doacoes_e_inscricoes(client, usuario, ong_a, ids):
    client.post("/api/donations", headers=usuario, json={"org_id": ids["org_b"], "amount": 10})
    client.post(f"/api/opportunities/{ids['opp_b']['id']}/register", headers=usuario)
    assert client.get("/api/ong/donations", headers=ong_a).get_json() == []
    assert client.get("/api/ong/registrations", headers=ong_a).get_json() == []


def test_usuario_nao_acessa_area_da_ong(client, usuario):
    assert client.post("/api/ong/needs", headers=usuario, json={}).status_code == 403
    assert client.get("/api/ong/donations", headers=usuario).status_code == 403


def test_ia_e_exclusiva_de_ong_e_exige_chave(client, usuario, ong_a):
    pedido = {"tarefa": "revisar", "texto": "Texto com mais de dez caracteres."}
    assert client.post("/api/ong/ia/escrever", headers=usuario, json=pedido).status_code == 403
    assert client.post("/api/ong/ia/escrever", headers=ong_a, json=pedido).status_code == 503


# ---------- Falhas da auditoria de 10/11 (corrigidas em 15/11) ----------

def test_doacao_nao_altera_meta_de_outra_ong(client, usuario, ids):
    need_b = ids["need_b"]
    client.post("/api/donations", headers=usuario, json={
        "org_id": ids["org_a"], "amount": 1000, "target_id": need_b["id"], "target_kind": "need"})
    assert client.get(f"/api/needs/{need_b['id']}").get_json()["raised"] == need_b["raised"]


def test_cadastro_recusa_email_invalido_e_senha_fraca(client):
    r = client.post("/auth/register", json={
        "name": "x", "email": "naoeumemail", "password": "1", "city": "y", "role": "user"})
    assert r.status_code == 400


def test_ong_nao_cria_meta_negativa(client, ong_a):
    r = client.post("/api/ong/needs", headers=ong_a, json={
        "title": "t", "description": "d", "goal": -50, "category": "Outras"})
    assert r.status_code == 400


def test_ong_nao_cria_vaga_no_passado(client, ong_a):
    r = client.post("/api/ong/opportunities", headers=ong_a, json={
        "title": "t", "description": "d", "category": "Outras", "date": "2001-01-01",
        "endDate": "2001-01-02", "time": "10:00", "location": "x", "slots": 2})
    assert r.status_code == 400


def test_requisicao_gigante_e_recusada(client, usuario):
    # 10 MB: acima do limite de 6 MB. (5 MB era pouco: "Editar ONG" com logo e
    # capa de 2 MB cada já envia ~5,4 MB, e isso precisa continuar funcionando.)
    r = client.put("/auth/me", headers=usuario, json={"photo": "A" * 10_000_000})
    assert r.status_code == 413
    assert "2 MB" in r.get_json()["error"]


def test_editar_ong_com_logo_e_capa_de_2mb_funciona(client, ong_a):
    imagem = "data:image/png;base64," + "A" * 2_700_000  # 2 MB em base64
    r = client.put("/api/ong/profile", headers=ong_a, json={"image": imagem, "cover": imagem})
    assert r.status_code == 200


def test_login_bloqueia_apos_varias_tentativas(client):
    codigos = [client.post("/auth/login", json={"email": "usuario@setho.com", "password": "x"}).status_code
               for _ in range(10)]
    assert 429 in codigos


def test_bloqueio_libera_quem_acerta_antes_do_limite(client):
    for _ in range(4):
        client.post("/auth/login", json={"email": "usuario@setho.com", "password": "x"})
    # 4 erros e depois a senha certa: entra e a contagem zera.
    assert client.post("/auth/login", json={"email": "usuario@setho.com", "password": "123456"}).status_code == 200
    for _ in range(4):
        assert client.post("/auth/login", json={"email": "usuario@setho.com", "password": "x"}).status_code == 401


def test_bloqueio_vale_mesmo_com_a_senha_certa(client):
    for _ in range(5):
        client.post("/auth/login", json={"email": "usuario@setho.com", "password": "x"})
    r = client.post("/auth/login", json={"email": "usuario@setho.com", "password": "123456"})
    assert r.status_code == 429
    assert "Tente de novo" in r.get_json()["error"]
    # Outra conta não é afetada.
    assert client.post("/auth/login", json={"email": "ong@setho.com", "password": "123456"}).status_code == 200
