"""selo Apoiador SETHO nas contas

Acrescenta users.supporter: marca as contas (usuários e ONGs) que doaram
para a manutenção da plataforma. Todas as contas existentes começam sem o selo.
Uma ONG mostra o selo quando a conta dona dela é apoiadora.

Revision ID: a7c3e91b2d40
Revises: ef56ec281cdb
Create Date: 2026-11-15 10:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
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
