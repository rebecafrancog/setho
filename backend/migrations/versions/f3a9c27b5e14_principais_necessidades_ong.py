"""principais necessidades da ONG

Acrescenta organizations.main_needs. O campo "Principais necessidades" já
existia na tela de cadastro, mas o texto não era salvo em lugar nenhum.

Revision ID: f3a9c27b5e14
Revises: e8b1a6d37c52
Create Date: 2026-11-15 18:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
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
