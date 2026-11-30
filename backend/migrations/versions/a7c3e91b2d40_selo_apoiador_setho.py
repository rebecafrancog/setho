"""selo Apoiador SETHO nas contas"""
from alembic import op
import sqlalchemy as sa

revision = 'a7c3e91b2d40'
down_revision = 'ef56ec281cdb'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('supporter', sa.Boolean(), nullable=False, server_default=sa.false())
        )


def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('supporter')
