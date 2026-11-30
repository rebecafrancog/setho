"""Configuração comum dos testes.

Os testes usam um banco SQLite em memória, criado e populado (seed) do zero
a cada teste: são rápidos, isolados e nunca tocam no banco real (Supabase).

Rodar (na pasta backend, com o venv ativado):
    python -m pytest
"""

import os
import sys

# As variáveis precisam existir ANTES de importar o app (config.py as lê na importação).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET_KEY"] = "chave-apenas-para-testes-automatizados-123456"
# Vazia (e não removida): o load_dotenv() do config.py não sobrescreve variáveis
# já definidas. Assim os testes NUNCA usam a chave real do backend/.env.
os.environ["GEMINI_API_KEY"] = ""
# Mesmo motivo: nenhum teste envia e-mail de verdade (cai no "plano B", o terminal).
os.environ["EMAIL_PROVEDORES"] = ""
# ID fictício: os testes do login com Google simulam o Google (nunca o chamam).
os.environ["GOOGLE_CLIENT_ID"] = "id-de-teste.apps.googleusercontent.com"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from app import app as flask_app  # noqa: E402
from models import db  # noqa: E402
import seed  # noqa: E402
import limite_login  # noqa: E402
from routes import ia_routes  # noqa: E402

SENHA = "123456"


@pytest.fixture()
def app():
    flask_app.config["TESTING"] = True
    limite_login.limpar_tudo()  # cada teste começa sem falhas de login
    ia_routes.limpar_limite_cadastro()  # e sem pedidos de IA no cadastro
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        seed.popular()
        yield flask_app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


def auth(client, email, senha=SENHA):
    resposta = client.post("/auth/login", json={"email": email, "password": senha})
    assert resposta.status_code == 200, resposta.get_json()
    return {"Authorization": "Bearer " + resposta.get_json()["access_token"]}


@pytest.fixture()
def usuario(client):
    return auth(client, "usuario@setho.com")


@pytest.fixture()
def ong_a(client):
    """Instituto Raízes do Amanhã."""
    return auth(client, "ong@setho.com")


@pytest.fixture()
def ong_b(client):
    """Patas Solidárias."""
    return auth(client, "patas@setho.com")


@pytest.fixture()
def ids(client):
    """Ids das ONGs do seed e de um item de cada tipo por ONG."""
    orgs = {o["name"]: o["id"] for o in client.get("/api/orgs").get_json()}
    a, b = orgs["Instituto Raízes do Amanhã"], orgs["Patas Solidárias"]
    needs = client.get("/api/needs").get_json()
    projects = client.get("/api/projects").get_json()
    opps = client.get("/api/opportunities").get_json()

    def primeiro(lista, org):
        return next(item for item in lista if item["org"] == org)

    return {
        "org_a": a,
        "org_b": b,
        "need_a": primeiro(needs, a),
        "need_b": primeiro(needs, b),
        "project_a": primeiro(projects, a),
        "opp_a": primeiro(opps, a),
        "opp_b": primeiro(opps, b),
    }
