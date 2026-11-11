"""Isolamento de dados entre ONGs, permissões e problemas de segurança conhecidos.

Testes marcados com xfail documentam falhas JÁ IDENTIFICADAS na auditoria e
ainda não corrigidas (o motivo indica o dia do plano). strict=True: quando a
correção for feita, o teste passa a "falhar" como XPASS e deve virar teste normal.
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


# ---------- Falhas conhecidas (auditoria de 10/11) ----------

@pytest.mark.xfail(strict=True, reason="C3 - alvo da doação não é validado contra a ONG (D3)")
def test_doacao_nao_altera_meta_de_outra_ong(client, usuario, ids):
    need_b = ids["need_b"]
    client.post("/api/donations", headers=usuario, json={
        "org_id": ids["org_a"], "amount": 1000, "target_id": need_b["id"], "target_kind": "need"})
    assert client.get(f"/api/needs/{need_b['id']}").get_json()["raised"] == need_b["raised"]


@pytest.mark.xfail(strict=True, reason="Validação de cadastro ausente (D3)")
def test_cadastro_recusa_email_invalido_e_senha_fraca(client):
    r = client.post("/auth/register", json={
        "name": "x", "email": "naoeumemail", "password": "1", "city": "y", "role": "user"})
    assert r.status_code == 400


@pytest.mark.xfail(strict=True, reason="Validação de regras de negócio ausente (D3)")
def test_ong_nao_cria_meta_negativa(client, ong_a):
    r = client.post("/api/ong/needs", headers=ong_a, json={
        "title": "t", "description": "d", "goal": -50, "category": "Outras"})
    assert r.status_code == 400


@pytest.mark.xfail(strict=True, reason="Validação de regras de negócio ausente (D3)")
def test_ong_nao_cria_vaga_no_passado(client, ong_a):
    r = client.post("/api/ong/opportunities", headers=ong_a, json={
        "title": "t", "description": "d", "category": "Outras", "date": "2001-01-01",
        "time": "10:00", "location": "x", "slots": 2})
    assert r.status_code == 400


@pytest.mark.xfail(strict=True, reason="Sem limite de tamanho de requisição (D3)")
def test_requisicao_gigante_e_recusada(client, usuario):
    r = client.put("/auth/me", headers=usuario, json={"photo": "A" * 5_000_000})
    assert r.status_code == 413


@pytest.mark.xfail(strict=True, reason="Sem limite de tentativas de login (D6)")
def test_login_bloqueia_apos_varias_tentativas(client):
    codigos = [client.post("/auth/login", json={"email": "usuario@setho.com", "password": "x"}).status_code
               for _ in range(10)]
    assert 429 in codigos
