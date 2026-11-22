"""Vagas: encerrar e reabrir (US02, RN02) e data de término estimada (RN03)."""

from datetime import date, timedelta

import pytest

DIA = (date.today() + timedelta(days=20)).isoformat()
DEPOIS = (date.today() + timedelta(days=22)).isoformat()
VAGA = {"title": "Mutirão de leitura", "description": "Leitura para crianças.", "category": "Educação",
        "date": DIA, "endDate": DEPOIS, "time": "09:00", "location": "Sede", "slots": 5,
        "requirements": "Gostar de ler."}


def _criar(client, ong, **mudanca):
    return client.post("/api/ong/opportunities", headers=ong, json={**VAGA, **mudanca})


def _no_mural(client, vaga_id):
    return vaga_id in [o["id"] for o in client.get("/api/opportunities").get_json()]


# ---------- data de término (RN03) ----------

def test_vaga_guarda_inicio_e_termino(client, ong_a):
    r = _criar(client, ong_a)
    assert r.status_code == 201
    vaga = r.get_json()["opportunity"]
    assert (vaga["date"], vaga["endDate"]) == (DIA, DEPOIS)


def test_termino_e_obrigatorio(client, ong_a):
    sem = {k: v for k, v in VAGA.items() if k != "endDate"}
    assert client.post("/api/ong/opportunities", headers=ong_a, json=sem).status_code == 400


def test_termino_antes_do_inicio_e_recusado(client, ong_a):
    antes = (date.today() + timedelta(days=19)).isoformat()
    r = _criar(client, ong_a, endDate=antes)
    assert r.status_code == 400
    assert "término" in r.get_json()["error"]


def test_termino_no_mesmo_dia_e_aceito(client, ong_a):
    assert _criar(client, ong_a, endDate=DIA).status_code == 201


def test_vaga_antiga_sem_termino_mostra_a_data_de_inicio(client, app, ids):
    from models import Opportunity, db
    with app.app_context():
        vaga = db.session.get(Opportunity, ids["opp_a"]["id"])
        vaga.end_date = None
        db.session.commit()
    publica = next(o for o in client.get("/api/opportunities").get_json() if o["id"] == ids["opp_a"]["id"])
    assert publica["endDate"] == publica["date"]


# ---------- encerrar e reabrir (US02, RN02) ----------

def test_ong_encerra_a_vaga_e_ela_nao_aceita_mais_inscricoes(client, ong_a, usuario):
    vaga_id = _criar(client, ong_a).get_json()["opportunity"]["id"]
    assert _no_mural(client, vaga_id)

    r = client.put(f"/api/ong/opportunities/{vaga_id}", headers=ong_a, json={"status": "Encerrado"})
    assert r.status_code == 200 and r.get_json()["opportunity"]["status"] == "Encerrado"
    assert not _no_mural(client, vaga_id)
    r = client.post(f"/api/opportunities/{vaga_id}/register", headers=usuario)
    assert r.status_code == 400
    # A ONG continua vendo a vaga encerrada na lista dela, para poder reabrir.
    minhas = client.get("/api/ong/opportunities", headers=ong_a).get_json()
    assert any(v["id"] == vaga_id and v["status"] == "Encerrado" for v in minhas)


def test_ong_reabre_a_vaga(client, ong_a, usuario):
    vaga_id = _criar(client, ong_a).get_json()["opportunity"]["id"]
    client.put(f"/api/ong/opportunities/{vaga_id}", headers=ong_a, json={"status": "Encerrado"})
    client.put(f"/api/ong/opportunities/{vaga_id}", headers=ong_a, json={"status": "Ativo"})
    assert _no_mural(client, vaga_id)
    assert client.post(f"/api/opportunities/{vaga_id}/register", headers=usuario).status_code == 201


@pytest.mark.parametrize("invalido", ["Fechado", "", "encerrado", None])
def test_status_invalido_e_recusado(client, ong_a, invalido):
    vaga_id = _criar(client, ong_a).get_json()["opportunity"]["id"]
    r = client.put(f"/api/ong/opportunities/{vaga_id}", headers=ong_a, json={"status": invalido})
    assert r.status_code == 400


def test_so_a_ong_dona_encerra(client, ong_a, ong_b, usuario):
    vaga_id = _criar(client, ong_a).get_json()["opportunity"]["id"]
    assert client.put(f"/api/ong/opportunities/{vaga_id}", headers=ong_b, json={"status": "Encerrado"}).status_code == 404
    assert client.put(f"/api/ong/opportunities/{vaga_id}", headers=usuario, json={"status": "Encerrado"}).status_code == 403
    assert _no_mural(client, vaga_id)
