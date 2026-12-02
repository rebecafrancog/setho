"""Vaga de voluntariado: ajuda da IA na descrição e nos requisitos, e quantidade de vagas positiva."""

import pytest

import ia_service

ROTA_IA = "/api/ong/ia/campo"


@pytest.fixture()
def gemini(monkeypatch):
    prompts = []

    def falso(prompt):
        prompts.append(prompt)
        return {"texto": "Texto melhorado.", "alteracoes": [], "dicas": []}

    monkeypatch.setattr(ia_service, "_executar", falso)
    return prompts


@pytest.mark.parametrize("campo, trecho", [
    ("vagaDescricao", "Descrição' de uma vaga de voluntariado"),
    ("vagaRequisitos", "Requisitos' de uma vaga de voluntariado"),
])
def test_ia_ajuda_nos_textos_da_vaga(client, gemini, ong_a, campo, trecho):
    r = client.post(ROTA_IA, headers=ong_a, json={
        "tarefa": "melhorar", "campo": campo, "texto": "vamos ler historias pras criancas no sabado",
    })
    assert r.status_code == 200
    assert trecho in gemini[0]


def test_ia_corrige_erros_nos_textos_da_vaga(client, gemini, ong_a):
    r = client.post(ROTA_IA, headers=ong_a, json={
        "tarefa": "revisar", "campo": "vagaRequisitos", "texto": "- gostar de crianssas\n- ter mais de 16 anos",
    })
    assert r.status_code == 200


def test_voluntario_nao_usa_a_ia_da_vaga(client, gemini, usuario):
    r = client.post(ROTA_IA, headers=usuario, json={
        "tarefa": "melhorar", "campo": "vagaDescricao", "texto": "vamos ler historias pras criancas",
    })
    assert r.status_code == 403
    assert gemini == []


@pytest.mark.parametrize("slots", [-1, -50, 0, "2.5", "dez", 10001])
def test_editar_vaga_com_quantidade_invalida_e_recusado(client, ong_a, ids, slots):
    r = client.put(f"/api/ong/opportunities/{ids['opp_a']['id']}", headers=ong_a, json={"slots": slots})
    assert r.status_code == 400
    assert "vagas" in r.get_json()["error"]


def test_editar_vaga_com_quantidade_valida(client, ong_a, ids):
    r = client.put(f"/api/ong/opportunities/{ids['opp_a']['id']}", headers=ong_a, json={"slots": 12})
    assert r.status_code == 200
    assert r.get_json()["opportunity"]["slots"] == 12
