"""Configuração do backend lida do arquivo .env.

Banco de dados: PostgreSQL hospedado no Supabase.
Use a URI do "Session pooler" (botão Connect no painel do Supabase):
    postgresql://postgres.<projeto>:<senha>@aws-0-<regiao>.pooler.supabase.com:5432/postgres
"""

import os

from dotenv import load_dotenv

load_dotenv()


def database_uri() -> str:
    """Valida e normaliza a URL do banco para o SQLAlchemy + psycopg 3."""
    url = (os.getenv("DATABASE_URL") or "").strip()
    if not url:
        raise RuntimeError(
            "DATABASE_URL não definida. No Supabase, clique em Connect > Session pooler, "
            "copie a URI e cole em backend/.env"
        )

    # SQLite: usado apenas pelos testes automatizados (banco descartável).
    if url.startswith("sqlite"):
        return url

    if url.startswith("mysql"):
        raise RuntimeError(
            "A DATABASE_URL ainda aponta para MySQL. O SETHO agora usa PostgreSQL no "
            "Supabase: troque pela URI do Session pooler."
        )

    # O Supabase entrega "postgresql://" (ou o antigo "postgres://"). O SQLAlchemy
    # precisa saber qual driver usar: "postgresql+psycopg://" = psycopg 3.
    for prefixo in ("postgres://", "postgresql://"):
        if url.startswith(prefixo):
            url = "postgresql+psycopg://" + url[len(prefixo):]
            break
    if not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("DATABASE_URL inválida: esperado postgresql://...")

    if "@" not in url:
        raise RuntimeError(
            "DATABASE_URL incompleta: falta 'usuario:senha@' antes do endereço do servidor."
        )

    # O Supabase exige conexão criptografada.
    if "sslmode=" not in url:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


def engine_options(uri: str) -> dict:
    if uri.startswith("sqlite"):
        return {}
    return {
        "pool_pre_ping": True,   # testa a conexão antes de usar (o pooler fecha conexões ociosas)
        "pool_recycle": 300,     # renova conexões a cada 5 minutos
        # Desliga "prepared statements" do psycopg: são incompatíveis com o
        # Transaction pooler do Supabase (porta 6543) e não fazem falta aqui.
        "connect_args": {"prepare_threshold": None},
    }


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY não está definida. Adicione-a em backend/.env")
