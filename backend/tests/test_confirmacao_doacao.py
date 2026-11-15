"""Confirmação de doações por Pix pela ONG.

Com chave Pix cadastrada, o dinheiro vai direto para a ONG e o SETHO não
sabe se o Pix foi pago. Por isso a doação fica "pendente" e só soma na meta
quando a ONG confirma no painel.
"""

import pytest


@pytest.fixture()
def ong_a_com_pix(client, ong_a):
    r = client.put("/api/ong/profile", headers=ong_a, json={"pixKey": "doacoes@raizes.org.br"})
    assert r.status_code == 200
    return ong_a


def _arrecadado(client, need_id):
    return next(n for n in client.get("/api/needs").get_json() if n["id"] == need_id)["raised"]


def _doar(client, usuario, ids, valor=40):
    r = client.post("/api/donations", headers=usuario, json={
        "org_id": ids["org_a"], "amount": valor,
        "target_id": ids["need_a"]["id"], "target_kind": "need",
    })
    assert r.status_code == 201
    return r.get_json()["donation"]


def _textos(client, headers):
    return [n["text"] for n in client.get("/api/me/notifications", headers=headers).get_json()]


def test_ong_sem_pix_confirma_na_hora(client, usuario, ids):
    antes = _arrecadado(client, ids["need_a"]["id"])
    doacao = _doar(client, usuario, ids)
    assert doacao["status"] == "confirmada"
    assert _arrecadado(client, ids["need_a"]["id"]) == antes + 40


def test_pix_real_fica_pendente_e_nao_soma_na_meta(client, usuario, ong_a_com_pix, ids):
    antes = _arrecadado(client, ids["need_a"]["id"])
    doacao = _doar(client, usuario, ids)
    assert doacao["status"] == "pendente"
    assert _arrecadado(client, ids["need_a"]["id"]) == antes
    assert any("aguarda a confirmação" in t for t in _textos(client, usuario))


def test_ong_confirma_e_o_valor_soma_na_meta(client, usuario, ong_a_com_pix, ids):
    antes = _arrecadado(client, ids["need_a"]["id"])
    doacao = _doar(client, usuario, ids)
    r = client.put(f"/api/ong/donations/{doacao['id']}", headers=ong_a_com_pix,
                   json={"status": "confirmada"})
    assert r.status_code == 200
    assert r.get_json()["status"] == "confirmada"
    assert _arrecadado(client, ids["need_a"]["id"]) == antes + 40
    assert any("confirmou o recebimento" in t for t in _textos(client, usuario))
    # Uma doação só é revisada uma vez: confirmar de novo não soma em dobro.
    again = client.put(f"/api/ong/donations/{doacao['id']}", headers=ong_a_com_pix,
                       json={"status": "confirmada"})
    assert again.status_code == 409
    assert _arrecadado(client, ids["need_a"]["id"]) == antes + 40


def test_ong_marca_nao_recebida_e_nada_soma(client, usuario, ong_a_com_pix, ids):
    antes = _arrecadado(client, ids["need_a"]["id"])
    doacao = _doar(client, usuario, ids)
    r = client.put(f"/api/ong/donations/{doacao['id']}", headers=ong_a_com_pix,
                   json={"status": "nao_recebida"})
    assert r.get_json()["status"] == "nao_recebida"
    assert _arrecadado(client, ids["need_a"]["id"]) == antes
    assert any("não encontrou o Pix" in t for t in _textos(client, usuario))


def test_ong_ve_o_nome_de_quem_doou(client, usuario, ong_a_com_pix, ids):
    _doar(client, usuario, ids)
    recebidas = client.get("/api/ong/donations", headers=ong_a_com_pix).get_json()
    assert recebidas[0]["donorName"]
    # Quem doou não recebe o campo donorName na própria lista.
    assert "donorName" not in client.get("/api/donations/me", headers=usuario).get_json()[0]


def test_outra_ong_nao_confirma_doacao_alheia(client, usuario, ong_a_com_pix, ong_b, ids):
    doacao = _doar(client, usuario, ids)
    r = client.put(f"/api/ong/donations/{doacao['id']}", headers=ong_b, json={"status": "confirmada"})
    assert r.status_code == 404


def test_usuario_comum_nao_confirma(client, usuario, ong_a_com_pix, ids):
    doacao = _doar(client, usuario, ids)
    r = client.put(f"/api/ong/donations/{doacao['id']}", headers=usuario, json={"status": "confirmada"})
    assert r.status_code == 403


def test_status_invalido_e_recusado(client, usuario, ong_a_com_pix, ids):
    doacao = _doar(client, usuario, ids)
    r = client.put(f"/api/ong/donations/{doacao['id']}", headers=ong_a_com_pix, json={"status": "pago"})
    assert r.status_code == 400
