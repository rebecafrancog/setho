"""Exclusão de conta a pedido da pessoa (direito de eliminação da LGPD).

Conta de voluntário/doador: a conta é APAGADA, junto com favoritos,
inscrições, notificações, códigos de recuperação e pedidos de selo. As
doações feitas continuam registradas SEM identificar a pessoa
(user_id = NULL), para que os valores arrecadados pelas ONGs fiquem certos.

Conta de ONG: a organização não pode sumir do banco, porque as doações que
ela recebeu fazem parte do histórico de quem doou. Por isso ela é
DESATIVADA e ANONIMIZADA: sai do catálogo, as vagas/necessidades/projetos
são encerrados, os dados de contato são apagados, e os dados da pessoa
responsável viram "Conta excluída" (sem e-mail, telefone, CPF ou senha que
funcione). Anonimizar é aceito pela LGPD como eliminação.
"""

import secrets
from datetime import datetime

from models import (
    Donation,
    Favorite,
    Need,
    Notification,
    Opportunity,
    Organization,
    PasswordResetToken,
    Project,
    Registration,
    SupporterRequest,
    User,
    db,
)

ENCERRADO = "Encerrado"


def _apagar_rastros_da_pessoa(user: User) -> None:
    Favorite.query.filter_by(user_id=user.id).delete()
    Notification.query.filter_by(user_id=user.id).delete()
    PasswordResetToken.query.filter_by(user_id=user.id).delete()
    SupporterRequest.query.filter_by(user_id=user.id).delete()
    Registration.query.filter_by(user_id=user.id).delete()
    # As doações ficam, mas sem dizer quem doou.
    Donation.query.filter_by(user_id=user.id).update({"user_id": None})


def _desativar_ong(org: Organization) -> None:
    agora = datetime.utcnow()
    org.deactivated_at = agora
    # Fica só o necessário para o histórico de quem doou: nome, cidade,
    # estado e causa. O resto (contato, documentos, textos, imagens) sai.
    org.description = ""
    for campo in ("district", "mission", "history", "main_needs", "cover",
                  "cnpj", "phone", "address", "cep", "pix_key"):
        setattr(org, campo, None)
    org.image_url = "/setho.jpeg"
    for modelo in (Need, Project, Opportunity):
        modelo.query.filter_by(org_id=org.id).update({"status": ENCERRADO})
    # Inscrições de voluntários nas vagas da ONG ficam encerradas.
    vagas = [v.id for v in Opportunity.query.filter_by(org_id=org.id).all()]
    if vagas:
        Registration.query.filter(Registration.opportunity_id.in_(vagas)).update(
            {"status": ENCERRADO}, synchronize_session=False
        )
    Favorite.query.filter_by(org_id=org.id).delete()
    Notification.query.filter_by(org_id=org.id).delete()


def _anonimizar(user: User) -> None:
    user.name = "Conta excluída"
    user.email = f"excluida-{user.id}@setho.invalid"  # libera o e-mail original
    user.set_password(secrets.token_urlsafe(32))       # ninguém sabe essa senha
    user.city = ""
    for campo in ("state", "cep", "phone", "photo", "cpf", "google_sub"):
        setattr(user, campo, None)
    user.supporter = False
    user.is_admin = False
    user.notifications_enabled = False
    user.token_version = (user.token_version or 0) + 1  # desconecta todos os aparelhos


def excluir_conta(user: User) -> None:
    """Exclui (ou anonimiza, se for ONG) a conta. Quem chama faz o commit."""
    org = Organization.query.filter_by(user_id=user.id).first()
    _apagar_rastros_da_pessoa(user)
    if org:
        _desativar_ong(org)
        _anonimizar(user)  # a conta continua só porque a ONG aponta para ela
    else:
        db.session.delete(user)
