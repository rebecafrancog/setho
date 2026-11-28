"""CPF nas contas de voluntário e CNPJ único nas ONGs

- users.cpf: CPF da conta de voluntário (só números, único). Contas que já
  existiam ficam sem CPF.
- organizations.cnpj: passa a ser guardado só com números e fica único.
  Os CNPJs que já existiam são padronizados aqui; se dois virarem o mesmo
  número, o primeiro fica com ele e os outros ficam vazios (a regra de
  unicidade não deixaria a migração terminar).

Revision ID: e1a7c3d9b5f2
Revises: d6e1f4b8a2c9
Create Date: 2026-11-22 10:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e1a7c3d9b5f2'
down_revision = 'd6e1f4b8a2c9'
branch_labels = None
depends_on = None


def upgrade():
    conexao = op.get_bind()
    vistos = set()
    for org_id, valor in conexao.execute(sa.text("SELECT id, cnpj FROM organizations ORDER BY id")).all():
        numeros = "".join(c for c in (valor or "") if c.isdigit()) or None
        if numeros and numeros in vistos:
            numeros = None
        if numeros:
            vistos.add(numeros)
        if numeros != valor:
            conexao.execute(
                sa.text("UPDATE organizations SET cnpj = :cnpj WHERE id = :id"),
                {"cnpj": numeros, "id": org_id},
            )

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('cpf', sa.String(length=11), nullable=True))
        batch_op.create_unique_constraint('uq_users_cpf', ['cpf'])

    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.create_unique_constraint('uq_organizations_cnpj', ['cnpj'])


def downgrade():
    with op.batch_alter_table('organizations', schema=None) as batch_op:
        batch_op.drop_constraint('uq_organizations_cnpj', type_='unique')

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_constraint('uq_users_cpf', type_='unique')
        batch_op.drop_column('cpf')
