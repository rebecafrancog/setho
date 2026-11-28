"""status da doação

Acrescenta donations.status: "pendente" (Pix de verdade esperando a ONG
confirmar), "confirmada" ou "nao_recebida". As doações que já existem
eram todas de demonstração e já contavam na meta: ficam "confirmada".

Revision ID: d6e1f4b8a2c9
Revises: b4d9e2a7f1c3
Create Date: 2026-11-15 21:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd6e1f4b8a2c9'
down_revision = 'b4d9e2a7f1c3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('donations', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('status', sa.String(length=20), nullable=False, server_default='confirmada')
        )


def downgrade():
    with op.batch_alter_table('donations', schema=None) as batch_op:
        batch_op.drop_column('status')
