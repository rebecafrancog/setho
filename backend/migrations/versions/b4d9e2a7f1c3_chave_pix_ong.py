"""chave Pix da ONG

Acrescenta organizations.pix_key. Com a chave cadastrada, a tela de doação
gera o QR Code e o "copia e cola" de um Pix de verdade, que cai direto na
conta da ONG. Sem chave, a ONG continua com o Pix de demonstração.

Revision ID: b4d9e2a7f1c3
Revises: f3a9c27b5e14
Create Date: 2026-11-15 20:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b4d9e2a7f1c3'
down_revision = 'f3a9c27b5e14'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('pix_key', sa.String(length=77), nullable=True))


def downgrade():
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.drop_column('pix_key')
