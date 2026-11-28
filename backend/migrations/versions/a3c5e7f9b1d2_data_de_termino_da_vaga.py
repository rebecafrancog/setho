"""data de término estimada da vaga

RN03: toda vaga tem data de início e de término estimada. Acrescenta
opportunities.end_date; as vagas que já existiam recebem a própria data de
início como término.

Revision ID: a3c5e7f9b1d2
Revises: f2b8d4c6a1e3
Create Date: 2026-11-22 20:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a3c5e7f9b1d2'
down_revision = 'f2b8d4c6a1e3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('opportunities', schema=None) as batch_op:
        batch_op.add_column(sa.Column('end_date', sa.String(length=20), nullable=True))
    op.execute("UPDATE opportunities SET end_date = date WHERE end_date IS NULL")


def downgrade():
    with op.batch_alter_table('opportunities', schema=None) as batch_op:
        batch_op.drop_column('end_date')
