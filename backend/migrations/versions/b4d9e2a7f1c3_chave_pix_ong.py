"""chave Pix da ONG"""
from alembic import op
import sqlalchemy as sa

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
