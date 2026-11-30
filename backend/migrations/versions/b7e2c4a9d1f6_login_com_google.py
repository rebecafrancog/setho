"""login com conta Google

Acrescenta users.google_sub (identificador fixo da conta Google, único) e
deixa users.password_hash opcional: quem entra só pelo Google não tem senha
no SETHO (pode criar uma depois em "Alterar senha" ou "Esqueci minha senha").

Revision ID: b7e2c4a9d1f6
Revises: a3c5e7f9b1d2
Create Date: 2026-11-29 15:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b7e2c4a9d1f6'
down_revision = 'a3c5e7f9b1d2'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('google_sub', sa.String(length=255), nullable=True))
        batch_op.create_unique_constraint('uq_users_google_sub', ['google_sub'])
        batch_op.alter_column('password_hash', existing_type=sa.String(length=255), nullable=True)


def downgrade():
    # Contas sem senha recebem um valor que não confere com nenhuma senha.
    op.execute("UPDATE users SET password_hash = 'sem-senha' WHERE password_hash IS NULL")
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column('password_hash', existing_type=sa.String(length=255), nullable=False)
        batch_op.drop_constraint('uq_users_google_sub', type_='unique')
        batch_op.drop_column('google_sub')
