"""selo Apoiador pela equipe: administradores e pedidos de selo

- users.is_admin: contas da equipe SETHO (aprovam pedidos e dão/tiram o selo).
- supporter_requests: pedidos de selo ("já apoiei no Apoia.se com este e-mail").

Revision ID: f2b8d4c6a1e3
Revises: e1a7c3d9b5f2
Create Date: 2026-11-22 14:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f2b8d4c6a1e3'
down_revision = 'e1a7c3d9b5f2'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('is_admin', sa.Boolean(), nullable=False, server_default=sa.false()))

    op.create_table(
        'supporter_requests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('apoia_email', sa.String(length=120), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pendente'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('supporter_requests', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_supporter_requests_user_id'), ['user_id'], unique=False)


def downgrade():
    with op.batch_alter_table('supporter_requests', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_supporter_requests_user_id'))
    op.drop_table('supporter_requests')

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('is_admin')
