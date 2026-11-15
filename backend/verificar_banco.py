"""Verifica se o banco configurado em DATABASE_URL está pronto (somente leitura).

Uso (na pasta backend, com o venv ativado):
    python verificar_banco.py

Confere: conexão, versão da migração aplicada, tabelas esperadas, RLS ativo
em todas elas (proteção da Data API do Supabase) e quantidade de registros.
Não altera nenhum dado.
"""

import sys

from sqlalchemy import inspect, text

from app import app
from models import db

ESPERADAS = {
    "users", "organizations", "password_reset_tokens", "donations", "favorites",
    "needs", "notifications", "opportunities", "projects", "registrations",
}


def main() -> int:
    ok = True
    with app.app_context():
        engine = db.engine
        print(f"Banco: {engine.dialect.name} em {engine.url.host}")
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            print("[ok] Conexão estabelecida")

            tabelas = set(inspect(conn).get_table_names())
            faltando = ESPERADAS - tabelas
            if faltando:
                ok = False
                print(f"[ERRO] Tabelas faltando: {sorted(faltando)}. Rode: flask --app app db upgrade")
            else:
                versao = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
                print(f"[ok] {len(ESPERADAS)} tabelas criadas (migração {versao})")

            if engine.dialect.name == "postgresql" and not faltando:
                sem_rls = conn.execute(text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND NOT rowsecurity"
                )).scalars().all()
                if sem_rls:
                    ok = False
                    print(f"[ERRO] Tabelas SEM RLS (expostas pela Data API do Supabase): {sem_rls}")
                else:
                    print("[ok] RLS ativo em todas as tabelas do esquema public")

            if not faltando:
                for tabela in ("users", "organizations", "needs", "projects", "opportunities", "donations"):
                    total = conn.execute(text(f'SELECT COUNT(*) FROM "{tabela}"')).scalar()
                    print(f"     {tabela}: {total} registro(s)")

    print("\nBanco pronto." if ok else "\nBanco com pendências (veja [ERRO] acima).")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
