import os

from dotenv import load_dotenv

load_dotenv()


def database_uri() -> str:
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


def origens_cors() -> list[str] | str:
    """Quais sites podem chamar a API pelo navegador (CORS).

    CORS_ORIGINS no .env, separados por vírgula. Ex. em produção:
        CORS_ORIGINS=https://setho.vercel.app
    Vazio = qualquer site (só para desenvolvimento local).
    """
    lista = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    return lista or "*"


def confiar_no_proxy() -> bool:
    """TRUST_PROXY=1 quando a API roda atrás de um proxy (ex.: Render).

    O proxy informa o IP real de quem fez o pedido no cabeçalho
    X-Forwarded-For. Só ligue com um proxy de verdade na frente: sem ele,
    qualquer pessoa poderia inventar esse cabeçalho e fingir outro IP.
    """
    return os.getenv("TRUST_PROXY") == "1"
