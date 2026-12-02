"""Filtros do e-mail no cadastro e confirmação por código."""

import re

import pytest

import confirmacao_email
from testes.documentos import novo_cpf

CADASTRO = {"name": "Nova Pessoa", "password": "Senha@123", "city": "Recife", "state": "PE",
            "cep": "50030000", "phone": "81988887777", "role": "user"}


@pytest.fixture()
def filtros(monkeypatch):
    """Liga os filtros e simula o DNS: só 'exemplo.com' e 'gmail.com' recebem e-mail."""
    monkeypatch.setenv("EMAIL_VERIFICAR_DOMINIO", "1")
    monkeypatch.setenv("EMAIL_CONFIRMAR_CADASTRO", "1")
    monkeypatch.setattr(confirmacao_email, "dominio_recebe_email",
                        lambda d: d in ("exemplo.com", "gmail.com"))


@pytest.fixture()
def codigos(monkeypatch):
    """Guarda os e-mails "enviados" para ler o código."""
    enviados = []
    from rotas import auth_routes
    monkeypatch.setattr(auth_routes, "enviar_email",
                        lambda para, assunto, texto, html=None: enviados.append((para, texto)) or "teste")
    return enviados


def pedir_codigo(client, email):
    return client.post("/auth/codigo-cadastro", json={"email": email})


def codigo_de(enviados):
    return re.search(r"\b(\d{6})\b", enviados[-1][1]).group(1)


# ---------- filtros ----------
def test_sugestao_de_digitacao():
    assert confirmacao_email.sugestao("ana@gmial.com") == "ana@gmail.com"
    assert confirmacao_email.sugestao("ana@hotmial.com") == "ana@hotmail.com"
    assert confirmacao_email.sugestao("ana@gmail.com") is None
    assert confirmacao_email.sugestao("contato@minhaong.org.br") is None


def test_verificacao_recusa_email_temporario(client, filtros):
    d = client.post("/auth/verificar-cadastro", json={"campo": "email", "valor": "a@mailinator.com"}).get_json()
    assert d["valido"] is False and "temporários" in d["mensagem"]


def test_verificacao_recusa_dominio_sem_email_e_sugere(client, filtros):
    d = client.post("/auth/verificar-cadastro", json={"campo": "email", "valor": "ana@gmial.com"}).get_json()
    assert d["valido"] is False
    assert "não recebe e-mails" in d["mensagem"] and d["sugestao"] == "ana@gmail.com"


def test_verificacao_aceita_dominio_real(client, filtros):
    d = client.post("/auth/verificar-cadastro", json={"campo": "email", "valor": "nova@exemplo.com"}).get_json()
    assert d["valido"] is True and d["disponivel"] is True


# ---------- código de confirmação ----------
def test_cadastro_sem_codigo_e_recusado(client, filtros):
    r = client.post("/auth/register", json={**CADASTRO, "email": "nova@exemplo.com", "cpf": novo_cpf()})
    assert r.status_code == 400 and "código" in r.get_json()["error"]


def test_cadastro_com_codigo_certo(client, filtros, codigos):
    r = pedir_codigo(client, "nova@exemplo.com")
    assert r.status_code == 200 and codigos[-1][0] == "nova@exemplo.com"
    ticket = r.get_json()["ticket"]
    assert codigo_de(codigos) not in ticket  # o código não vai no ticket
    r = client.post("/auth/register", json={**CADASTRO, "email": "nova@exemplo.com", "cpf": novo_cpf(),
                                            "ticket": ticket, "codigo": codigo_de(codigos)})
    assert r.status_code == 201, r.get_json()


def test_codigo_errado_e_limite_de_erros(client, filtros, codigos):
    ticket = pedir_codigo(client, "nova@exemplo.com").get_json()["ticket"]
    certo = codigo_de(codigos)
    errado = "000000" if certo != "000000" else "111111"
    dados = {**CADASTRO, "email": "nova@exemplo.com", "cpf": novo_cpf(), "ticket": ticket}
    for _ in range(confirmacao_email.MAX_ERROS_CODIGO):
        r = client.post("/auth/register", json={**dados, "codigo": errado})
        assert "incorreto" in r.get_json()["error"]
    r = client.post("/auth/register", json={**dados, "codigo": certo})
    assert r.status_code == 400 and "Erros demais" in r.get_json()["error"]


def test_codigo_de_um_email_nao_serve_para_outro(client, filtros, codigos):
    ticket = pedir_codigo(client, "nova@exemplo.com").get_json()["ticket"]
    r = client.post("/auth/register", json={**CADASTRO, "email": "outra@exemplo.com", "cpf": novo_cpf(),
                                            "ticket": ticket, "codigo": codigo_de(codigos)})
    assert r.status_code == 400 and "outro e-mail" in r.get_json()["error"]


def test_pedir_codigo_recusa_email_ja_cadastrado_e_temporario(client, filtros, codigos):
    assert pedir_codigo(client, "usuario@setho.com").status_code in (400, 409)
    assert pedir_codigo(client, "x@yopmail.com").status_code == 400
    assert codigos == []


def test_reenviar_codigo_tem_intervalo(client, filtros, codigos):
    assert pedir_codigo(client, "nova@exemplo.com").status_code == 200
    r = pedir_codigo(client, "nova@exemplo.com")
    assert r.status_code == 429 and "Aguarde" in r.get_json()["error"]


def test_confirmacao_desligada_dispensa_codigo(client, filtros, codigos, monkeypatch):
    """Com EMAIL_CONFIRMAR_CADASTRO=0 nenhum e-mail sai e a conta é criada direto."""
    monkeypatch.setenv("EMAIL_CONFIRMAR_CADASTRO", "0")
    r = pedir_codigo(client, "nova@exemplo.com")
    assert r.status_code == 200
    assert r.get_json()["dispensado"] is True and r.get_json()["ticket"] is None
    assert codigos == []
    r = client.post("/auth/register", json={**CADASTRO, "email": "nova@exemplo.com", "cpf": novo_cpf()})
    assert r.status_code == 201, r.get_json()
