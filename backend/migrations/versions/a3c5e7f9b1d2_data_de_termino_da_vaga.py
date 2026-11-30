"""data de término estimada da vaga"""
from alembic import op
import sqlalchemy as sa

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
