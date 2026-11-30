"""Exclusão de conta a pedido da pessoa (direito de eliminação da LGPD)."""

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
    Donation.query.filter_by(user_id=user.id).update({"user_id": None})


def _desativar_ong(org: Organization) -> None:
    agora = datetime.utcnow()
    org.deactivated_at = agora
    org.description = ""
    for campo in ("district", "mission", "history", "main_needs", "cover",
                  "cnpj", "phone", "address", "cep", "pix_key"):
        setattr(org, campo, None)
    org.image_url = "/setho.jpeg"
    for modelo in (Need, Project, Opportunity):
        modelo.query.filter_by(org_id=org.id).update({"status": ENCERRADO})
    vagas = [v.id for v in Opportunity.query.filter_by(org_id=org.id).all()]
    if vagas:
        Registration.query.filter(Registration.opportunity_id.in_(vagas)).update(
            {"status": ENCERRADO}, synchronize_session=False
        )
    Favorite.query.filter_by(org_id=org.id).delete()
    Notification.query.filter_by(org_id=org.id).delete()


def _anonimizar(user: User) -> None:
    user.name = "Conta excluída"
    user.email = f"excluida-{user.id}@setho.invalid"
    user.set_password(secrets.token_urlsafe(32))
    user.city = ""
    for campo in ("state", "cep", "phone", "photo", "cpf", "google_sub"):
        setattr(user, campo, None)
    user.supporter = False
    user.is_admin = False
    user.notifications_enabled = False
    user.token_version = (user.token_version or 0) + 1


def excluir_conta(user: User) -> None:
    """Exclui (ou anonimiza, se for ONG) a conta."""
    org = Organization.query.filter_by(user_id=user.id).first()
    _apagar_rastros_da_pessoa(user)
    if org:
        _desativar_ong(org)
        _anonimizar(user)
    else:
        db.session.delete(user)
