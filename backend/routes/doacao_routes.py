"""Doações.

O SETHO não recebe nem movimenta dinheiro: o POST registra a doação.
- ONG com chave Pix: a pessoa paga direto para a ONG (Pix de verdade) e a
  doação fica "pendente" até a ONG confirmar que o dinheiro chegou. Só então
  o valor soma na meta (ver confirmar_doacao).
- ONG sem chave Pix: Pix de demonstração; a doação já nasce "confirmada".
"""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from authz import current_identity, require_user_role
from models import (
    DOACAO_CONFIRMADA,
    DOACAO_PENDENTE,
    Donation,
    Need,
    Organization,
    Project,
    add_notification,
    db,
)

donation_bp = Blueprint("donations", __name__, url_prefix="/api")

DOACAO_MAXIMA = Decimal("100000.00")  # R$ 100.000,00 por doação


def _campaign(target_id, target_kind):
    if not target_id:
        return None
    if target_kind == "project":
        return db.session.get(Project, target_id)
    return db.session.get(Need, target_id) or db.session.get(Project, target_id)


def confirmar_doacao(donation: Donation, org: Organization) -> None:
    """Marca a doação como confirmada e soma o valor na meta da campanha."""
    donation.status = DOACAO_CONFIRMADA
    campaign = _campaign(donation.target_id, donation.target_kind)
    if campaign and campaign.org_id == org.id:
        campaign.raised = Decimal(campaign.raised or 0) + Decimal(donation.amount)
        if campaign.raised >= campaign.goal:
            add_notification(f"{campaign.title} atingiu a meta.", org_id=org.id)


@donation_bp.route("/donations", methods=["POST"])
@jwt_required()
def create_donation():
    identity, error = require_user_role()
    if error:
        return error

    data = request.get_json() or {}
    # Decimal (e não float) porque a coluna é Numeric(12, 2): somar float com
    # Decimal dá erro, e float acumula erros de arredondamento em dinheiro.
    try:
        amount = Decimal(str(data.get("amount", 0))).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        amount = Decimal("0")
    if not amount.is_finite() or amount < 1:
        return jsonify({"error": "Informe um valor de pelo menos R$ 1."}), 400
    # Teto por doação: evita valores digitados por engano (ex.: um zero a mais)
    # e fica bem abaixo do limite da coluna Numeric(12, 2). O site usa o mesmo.
    if amount > DOACAO_MAXIMA:
        return jsonify({"error": "O valor máximo por doação é R$ 100.000,00."}), 400

    org = db.session.get(Organization, data.get("org_id"))
    if not org or org.deactivated_at:  # ONG que excluiu a conta não recebe doações
        return jsonify({"error": "ONG não encontrada"}), 404

    target_id = data.get("target_id")
    target_kind = data.get("target_kind")
    campaign = _campaign(target_id, target_kind)
    if target_id and not campaign:
        return jsonify({"error": "Necessidade ou projeto não encontrado"}), 404
    # A campanha precisa ser da MESMA ONG que recebe a doação. Sem isto, dava
    # para doar "para a ONG A" e fazer subir a meta de uma campanha da ONG B.
    if campaign and campaign.org_id != org.id:
        return jsonify({"error": "Esta necessidade ou projeto não pertence a esta ONG"}), 400
    # O título vem do banco, não do navegador: assim ninguém grava um texto
    # qualquer no histórico de doações.
    target_title = campaign.title if campaign else "Apoio à organização"

    donation = Donation(
        org_id=org.id,
        user_id=identity["id"],
        amount=amount,
        target_id=campaign.id if campaign else None,
        target_kind="project" if isinstance(campaign, Project) else ("need" if campaign else None),
        target_title=target_title,
        status=DOACAO_PENDENTE if org.pix_key else DOACAO_CONFIRMADA,
    )
    db.session.add(donation)

    if donation.status == DOACAO_PENDENTE:
        add_notification(
            f"Sua doação por Pix de R$ {amount:.2f} para {org.name} foi registrada "
            "e aguarda a confirmação da ONG.",
            user_id=identity["id"],
        )
        add_notification(
            f"Nova doação por Pix de R$ {amount:.2f} aguardando sua confirmação.", org_id=org.id
        )
    else:
        confirmar_doacao(donation, org)
        add_notification(
            f"Sua doação de R$ {amount:.2f} para {org.name} foi confirmada.",
            user_id=identity["id"],
        )
        add_notification(f"Nova doação de R$ {amount:.2f}", org_id=org.id)

    db.session.commit()
    return jsonify({"message": "Doação registrada", "donation": donation.to_dict()}), 201


@donation_bp.route("/donations/me", methods=["GET"])
@jwt_required()
def my_donations():
    identity = current_identity()
    items = (
        Donation.query.filter_by(user_id=identity["id"])
        .order_by(Donation.created_at.desc())
        .all()
    )
    return jsonify([item.to_dict() for item in items]), 200
