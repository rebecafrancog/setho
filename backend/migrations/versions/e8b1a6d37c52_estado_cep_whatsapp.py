"""estado, CEP e WhatsApp nas contas; CEP nas ONGs

users: state (sigla), cep e phone (WhatsApp com DDD), só números.
organizations: cep (estado e telefone já existiam).
Todas as colunas aceitam vazio: as contas antigas não têm esses dados.

Revision ID: e8b1a6d37c52
Revises: c5d2f8a41e93
Create Date: 2026-11-15 16:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e8b1a6d37c52'
down_revision = 'c5d2f8a41e93'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('state', sa.String(length=2), nullable=True))
        batch_op.add_column(sa.Column('cep', sa.String(length=8), nullable=True))
        batch_op.add_column(sa.Column('phone', sa.String(length=11), nullable=True))
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('cep', sa.String(length=8), nullable=True))


def downgrade():
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.drop_column('cep')
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('phone')
        batch_op.drop_column('cep')
        batch_op.drop_column('state')
