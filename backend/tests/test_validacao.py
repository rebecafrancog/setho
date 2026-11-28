"""Regras de negócio dos cadastros da ONG (validacao.py)."""

from models import Opportunity, db

VAGA = {"title": "t", "description": "d", "category": "Outras", "date": "2099-01-01",
        "endDate": "2099-01-02", "time": "10:00", "location": "x", "slots": 2}
NECESSIDADE = {"title": "t", "description": "d", "goal": 100, "category": "Outras"}


def test_meta_em_texto_e_recusada_sem_derrubar_o_servidor(client, ong_a):
    r = client.post("/api/ong/needs", headers=ong_a, json={**NECESSIDADE, "goal": "abc"})
    assert r.status_code == 400
    assert "meta" in r.get_json()["error"].lower()


def test_meta_zero_e_recusada_tambem_na_edicao(client, ong_a, ids):
    r = client.put(f"/api/ong/needs/{ids['need_a']['id']}", headers=ong_a, json={"goal": 0})
    assert r.status_code == 400


def test_projeto_com_prazo_no_passado_e_recusado(client, ong_a):
    r = client.post("/api/ong/projects", headers=ong_a, json={
        "title": "t", "description": "d", "goal": 100, "deadline": "2001-01-01"})
    assert r.status_code == 400


def test_vagas_invalidas_sao_recusadas(client, ong_a):
    for slots in [0, -3, "muitas"]:
        r = client.post("/api/ong/opportunities", headers=ong_a, json={**VAGA, "slots": slots})
        assert r.status_code == 400, slots


def test_vaga_valida_continua_sendo_criada(client, ong_a):
    assert client.post("/api/ong/opportunities", headers=ong_a, json=VAGA).status_code == 201


def test_editar_vaga_antiga_mantendo_a_data_e_permitido(app, client, ong_a, ids):
    # Uma vaga cuja data já passou ainda pode ter outros campos editados.
    vaga = db.session.get(Opportunity, ids["opp_a"]["id"])
    vaga.date = "2001-01-01"
    db.session.commit()

    r = client.put(f"/api/ong/opportunities/{vaga.id}", headers=ong_a,
                   json={"date": "2001-01-01", "title": "Novo título"})
    assert r.status_code == 200
    # ...mas não pode ser movida para outra data no passado.
    r = client.put(f"/api/ong/opportunities/{vaga.id}", headers=ong_a, json={"date": "2001-02-01"})
    assert r.status_code == 400
