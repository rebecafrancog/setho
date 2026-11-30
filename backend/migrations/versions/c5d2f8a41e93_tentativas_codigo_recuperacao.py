"""tentativas no código de recuperação de senha"""
from alembic import op
import sqlalchemy as sa

revision = 'c5d2f8a41e93'
down_revision = 'a7c3e91b2d40'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('password_reset_tokens', schema=None) as batch_op:
        batch_op.add_column(sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'))


def downgrade():
    with op.batch_alter_table('password_reset_tokens', schema=None) as batch_op:
        batch_op.drop_column('attempts')
