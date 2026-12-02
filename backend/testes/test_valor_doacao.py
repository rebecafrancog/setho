"""Valor da doação: mínimo de R$ 1 e máximo de R$ 100.000,00."""

import pytest


@pytest.mark.parametrize("valor", [1, 12.5, "250", 100000])
def test_valores_aceitos(client, usuario, ids, valor):
    r = client.post("/api/donations", headers=usuario, json={"org_id": ids["org_a"], "amount": valor})
    assert r.status_code == 201, r.get_json()


@pytest.mark.parametrize("valor", [0, 0.5, -5, "abc", 100000.01, 99999999])
def test_valores_recusados(client, usuario, ids, valor):
    r = client.post("/api/donations", headers=usuario, json={"org_id": ids["org_a"], "amount": valor})
    assert r.status_code == 400
    assert "R$" in r.get_json()["error"]
