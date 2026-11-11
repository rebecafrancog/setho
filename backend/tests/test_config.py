"""Validação da DATABASE_URL (PostgreSQL / Supabase)."""

import pytest

import config


@pytest.fixture()
def url(monkeypatch):
    def definir(valor):
        monkeypatch.setenv("DATABASE_URL", valor)
        return config.database_uri()
    return definir


def test_url_do_supabase_vira_driver_psycopg_com_ssl(url):
    resultado = url("postgresql://postgres.abc:senha@aws-0-sa-east-1.pooler.supabase.com:5432/postgres")
    assert resultado.startswith("postgresql+psycopg://postgres.abc:senha@")
    assert resultado.endswith("?sslmode=require")


def test_prefixo_antigo_postgres_tambem_e_aceito(url):
    assert url("postgres://u:s@h:5432/db").startswith("postgresql+psycopg://")


def test_sslmode_existente_e_mantido(url):
    assert url("postgresql://u:s@h:5432/db?sslmode=verify-full").count("sslmode") == 1


def test_mysql_e_recusado_com_mensagem_clara(url):
    with pytest.raises(RuntimeError, match="Supabase"):
        url("mysql://root:senha@host:3306/railway")


def test_url_sem_usuario_e_senha_e_recusada(url):
    with pytest.raises(RuntimeError, match="incompleta"):
        url("postgresql://iriguchi.proxy.rlwy.net:59719")


def test_url_ausente_e_recusada(url):
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        url("")


def test_opcoes_do_postgres_desligam_prepared_statements():
    opcoes = config.engine_options("postgresql+psycopg://u:s@h/db")
    assert opcoes["pool_pre_ping"] is True
    assert opcoes["connect_args"]["prepare_threshold"] is None
    assert config.engine_options("sqlite://") == {}
