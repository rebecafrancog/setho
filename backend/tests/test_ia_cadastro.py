"""Ajuda da IA na tela "Cadastrar minha ONG" (rota sem login)."""

import pytest

import ia_service

ROTA = "/api/ong/ia/cadastro"
PEDIDO = {
    "tarefa": "melhorar",
    "campo": "mission",
    "texto": "a gente ajuda as criancas do bairro com reforso escolar",
    "contexto": {"nome": "Instituto Teste", "causa": "Educação", "cidade": "Recife", "estado": "PE"},
}


@pytest.fixture()
def gemini(monkeypatch):
    """Mock: em vez de chamar o Gemini, guarda o prompt e devolve uma resposta pronta."""
    prompts = []

    def falso(prompt):
        prompts.append(prompt)
        return {"texto": "Garantir reforço escolar às crianças do bairro.", "alteracoes": [], "dicas": []}

    monkeypatch.setattr(ia_service, "_executar", falso)
    return prompts


def test_funciona_sem_login(client, gemini):
    r = client.post(ROTA, json=PEDIDO)
    assert r.status_code == 200
    assert r.get_json()["texto"].startswith("Garantir")


def test_prompt_leva_formato_do_campo_e_dados_da_ong(client, gemini):
    client.post(ROTA, json=PEDIDO)
    prompt = gemini[-1]
    assert "Campo 'Missão'" in prompt
    assert "Instituto Teste" in prompt and "Recife - PE" in prompt
    assert PEDIDO["texto"] in prompt


def test_revisar_mantem_o_formato_original(client, gemini):
    client.post(ROTA, json={**PEDIDO, "tarefa": "revisar"})
    assert "Campo 'Missão'" not in gemini[-1]


@pytest.mark.parametrize("mudanca", [
    {"tarefa": "divulgar"},
    {"campo": "cnpj"},
    {"texto": "curto"},
    {"texto": "a" * 1501},
])


def test_pedidos_invalidos_sao_recusados(client, gemini, mudanca):
    assert client.post(ROTA, json={**PEDIDO, **mudanca}).status_code == 400
    assert gemini == []


def test_limite_de_10_pedidos_por_hora(client, gemini):
    codigos = [client.post(ROTA, json=PEDIDO).status_code for _ in range(11)]
    assert codigos[:10] == [200] * 10
    assert codigos[10] == 429
    assert len(gemini) == 10


def test_pedido_invalido_nao_gasta_a_cota(client, gemini):
    for _ in range(10):
        client.post(ROTA, json={**PEDIDO, "texto": "curto"})
    assert client.post(ROTA, json=PEDIDO).status_code == 200


def test_sem_chave_da_ia_responde_503(client):
    r = client.post(ROTA, json=PEDIDO)
    assert r.status_code == 503
    assert "GEMINI_API_KEY" in r.get_json()["error"]
