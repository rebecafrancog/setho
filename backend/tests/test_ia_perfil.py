"""Ajuda da IA na tela "Editar minha ONG" (rota com login, limite por ONG)."""

import pytest

import ia_service
from routes.ia_routes import LIMITE_PERFIL

ROTA = "/api/ong/ia/campo"
PEDIDO = {
    "tarefa": "melhorar",
    "campo": "description",
    "texto": "a gente da reforso escolar e oficinas pras criancas do bairro",
}


@pytest.fixture()
def gemini(monkeypatch):
    """Mock: em vez de chamar o Gemini, guarda o prompt e devolve uma resposta pronta."""
    prompts = []

    def falso(prompt):
        prompts.append(prompt)
        return {"texto": "Oferecemos reforço escolar e oficinas.", "alteracoes": [], "dicas": []}

    monkeypatch.setattr(ia_service, "_executar", falso)
    return prompts


def test_exige_login(client, gemini):
    assert client.post(ROTA, json=PEDIDO).status_code == 401
    assert gemini == []


def test_usuario_comum_nao_usa(client, gemini, usuario):
    assert client.post(ROTA, headers=usuario, json=PEDIDO).status_code == 403
    assert gemini == []


def test_ong_recebe_a_sugestao(client, gemini, ong_a):
    r = client.post(ROTA, headers=ong_a, json=PEDIDO)
    assert r.status_code == 200
    assert r.get_json()["texto"].startswith("Oferecemos")


def test_contexto_vem_do_banco_e_nao_do_navegador(client, gemini, ong_a):
    # Mesmo que o pedido traga outro nome, a IA recebe os dados reais da ONG.
    client.post(ROTA, headers=ong_a, json={**PEDIDO, "contexto": {"nome": "ONG Falsa", "cidade": "Lugar Nenhum"}})
    prompt = gemini[-1]
    assert "Instituto Raízes do Amanhã" in prompt and "João Pessoa - PB" in prompt
    assert "ONG Falsa" not in prompt and "Lugar Nenhum" not in prompt
    assert "Campo 'Descrição'" in prompt


@pytest.mark.parametrize("mudanca", [
    {"tarefa": "divulgar"},   # tarefa que não existe nesta ajuda
    {"campo": "cnpj"},        # campo sem ajuda da IA
    {"texto": "curto"},       # menos de 10 caracteres
])
def test_pedidos_invalidos_sao_recusados(client, gemini, ong_a, mudanca):
    assert client.post(ROTA, headers=ong_a, json={**PEDIDO, **mudanca}).status_code == 400
    assert gemini == []


def test_limite_por_ong(client, gemini, ong_a, ong_b):
    codigos = [client.post(ROTA, headers=ong_a, json=PEDIDO).status_code for _ in range(LIMITE_PERFIL + 1)]
    assert codigos[:LIMITE_PERFIL] == [200] * LIMITE_PERFIL
    assert codigos[LIMITE_PERFIL] == 429
    # O limite é de cada ONG: a outra ONG continua usando normalmente.
    assert client.post(ROTA, headers=ong_b, json=PEDIDO).status_code == 200


def test_limite_da_ong_nao_gasta_o_do_cadastro(client, gemini, ong_a):
    for _ in range(LIMITE_PERFIL):
        client.post(ROTA, headers=ong_a, json=PEDIDO)
    cadastro = {**PEDIDO, "contexto": {"nome": "Nova"}}
    assert client.post("/api/ong/ia/cadastro", json=cadastro).status_code == 200


def test_sem_chave_da_ia_responde_503(client, ong_a):
    assert client.post(ROTA, headers=ong_a, json=PEDIDO).status_code == 503
