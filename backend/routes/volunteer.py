"""Inscrição de voluntários em vagas.

POST precisa de token. GET /api/me/registrations devolve as inscrições
da pessoa logada, usado na tela "Meus voluntariados".
"""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from authz import current_identity, require_user_role
from models import Opportunity, Registration, add_notification, db

volunteer_bp = Blueprint("volunteer", __name__, url_prefix="/api")


@volunteer_bp.route("/opportunities/<int:opp_id>/register", methods=["POST"])
@jwt_required()
def register_for_opportunity(opp_id):
    identity, error = require_user_role()
    if error:
        return error

    opp = Opportunity.query.get_or_404(opp_id)
    if opp.status != "Ativo":
        return jsonify({"error": "Esta oportunidade não está mais ativa"}), 400
    if len(opp.registrations) >= opp.slots:
        return jsonify({"error": "Vagas esgotadas para esta oportunidade"}), 400

    already = Registration.query.filter_by(
        user_id=identity["id"], opportunity_id=opp_id
    ).first()
    if already:
        return jsonify({"error": "Você já está inscrito nesta oportunidade"}), 400

    registration = Registration(user_id=identity["id"], opportunity_id=opp_id)
    db.session.add(registration)
    add_notification(f"Voluntariado confirmado: {opp.title}", user_id=identity["id"])
    add_notification(f"Novo voluntário: {identity.get('name')}", org_id=opp.org_id)
    db.session.commit()

    return jsonify({
        "message": "Inscrição realizada com sucesso!",
        "registration": registration.to_dict(),
    }), 201


@volunteer_bp.route("/me/registrations", methods=["GET"])
@jwt_required()
def my_registrations():
    identity = current_identity()
    status = request.args.get("status")
    query = Registration.query.filter_by(user_id=identity["id"])
    if status and status != "all":
        query = query.filter_by(status=status)
    items = query.order_by(Registration.registered_at.desc()).all()
    return jsonify([item.to_dict() for item in items]), 200
