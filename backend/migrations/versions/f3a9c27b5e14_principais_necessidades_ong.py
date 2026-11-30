"""principais necessidades da ONG"""
from alembic import op
import sqlalchemy as sa

revision = 'f3a9c27b5e14'
down_revision = 'e8b1a6d37c52'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('main_needs', sa.Text(), nullable=True))


def downgrade():
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.drop_column('main_needs')
