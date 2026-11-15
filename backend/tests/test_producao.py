"""Configurações para publicar na internet (Render + Vercel)."""

import pytest
from werkzeug.middleware.proxy_fix import ProxyFix

import ia_service
from config import confiar_no_proxy, origens_cors

PEDIDO_IA = {"tarefa": "revisar", "campo": "mission", "texto": "ajudamos criancas do bairro"}


def test_cors_sem_configuracao_libera_tudo_para_desenvolvimento(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert origens_cors() == "*"


def test_cors_aceita_lista_e_ignora_barra_final(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://setho.vercel.app/, http://localhost:5173")
    assert origens_cors() == ["https://setho.vercel.app", "http://localhost:5173"]


def test_proxy_so_e_confiavel_quando_ligado(monkeypatch):
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    assert confiar_no_proxy() is False
    monkeypatch.setenv("TRUST_PROXY", "1")
    assert confiar_no_proxy() is True


@pytest.fixture()
def atras_do_proxy(app, monkeypatch):
    """Simula o Render: a API atrás de um proxy que manda X-Forwarded-For."""
    monkeypatch.setattr(app, "wsgi_app", ProxyFix(app.wsgi_app, x_for=1))
    monkeypatch.setattr(ia_service, "_executar", lambda prompt: {"texto": "ok", "alteracoes": [], "dicas": []})
    return app.test_client()


def test_atras_do_proxy_cada_pessoa_tem_o_proprio_limite(atras_do_proxy):
    def pedir(ip):
        return atras_do_proxy.post("/api/ong/ia/cadastro", json=PEDIDO_IA,
                                   headers={"X-Forwarded-For": ip}).status_code

    assert [pedir("200.1.1.1") for _ in range(10)] == [200] * 10
    assert pedir("200.1.1.1") == 429        # a pessoa A chegou ao limite...
    assert pedir("200.2.2.2") == 200        # ...e a pessoa B continua podendo usar
