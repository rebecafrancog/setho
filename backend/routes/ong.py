"""Área da ONG: perfil e publicação de vagas.

Tudo aqui exige JWT e role == 'ong'. O prefixo é /api/ong.
"""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from authz import current_identity, require_ong
from models import Organization, Opportunity, User, add_notification, db
from validacao import cep, data_futura, nome_cidade, nome_ong, uf, vagas, whatsapp

ong_bp = Blueprint("ong", __name__, url_prefix="/api/ong")


@ong_bp.route("/profile", methods=["POST"])
@jwt_required()
def setup_ong_profile():
    identity = current_identity()
    if identity.get("role") != "ong":
        return jsonify({"error": "Acesso restrito a contas do tipo ONG"}), 403

    existing = Organization.query.filter_by(user_id=identity["id"]).first()
    if existing:
        return jsonify({"error": "Perfil de ONG já cadastrado para esta conta"}), 400

    data = request.get_json() or {}
    required = ["name", "city", "state", "cep", "phone", "category", "description"]
    if not all(data.get(field) for field in required):
        return jsonify({"error": "Preencha nome, CEP, estado, cidade, WhatsApp, categoria e descrição"}), 400

    org = Organization(
        user_id=identity["id"],
        name=nome_ong(data["name"]),
        city=nome_cidade(data["city"]),
        district=data.get("district"),
        category=data.get("category"),
        description=data.get("description"),
        mission=data.get("mission"),
        history=data.get("history"),
        main_needs=data.get("mainNeeds"),
        image_url=data.get("image") or "/setho.jpeg",
        cover=data.get("cover"),
        cnpj=data.get("cnpj"),
        phone=whatsapp(data["phone"]),
        address=data.get("address"),
        state=uf(data["state"]),
        cep=cep(data["cep"]),
    )
    db.session.add(org)
    db.session.commit()
    return jsonify({"message": "Perfil criado com sucesso", "org": org.to_dict()}), 201


@ong_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_ong_profile():
    _identity, org, error = require_ong()
    if error:
        return error
    if not org:
        return jsonify({"error": "Cadastre os dados da sua ONG"}), 404
    return jsonify(org.to_dict()), 200


@ong_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_ong_profile():
    _identity, org, error = require_ong()
    if error:
        return error
    if not org:
        return jsonify({"error": "Cadastre os dados da sua ONG"}), 404

    data = request.get_json() or {}
    for field in ["district", "category", "description", "mission", "history", "cover", "cnpj", "address"]:
        if field in data:
            setattr(org, field, data[field])
    if "name" in data:
        org.name = nome_ong(data["name"])
    if "city" in data:
        org.city = nome_cidade(data["city"])
    if "mainNeeds" in data:
        org.main_needs = data["mainNeeds"]
    if "state" in data:
        org.state = uf(data["state"])
    if "cep" in data:
        org.cep = cep(data["cep"])
    if "phone" in data:
        org.phone = whatsapp(data["phone"])
    if "image" in data:
        org.image_url = data["image"]
    db.session.commit()
    return jsonify({"message": "Informações atualizadas", "org": org.to_dict()}), 200


@ong_bp.route("/opportunities", methods=["GET"])
@jwt_required()
def list_own_opportunities():
    _identity, org, error = require_ong()
    if error:
        return error
    if not org:
        return jsonify({"error": "Cadastre os dados da sua ONG"}), 404
    return jsonify([item.to_dict() for item in org.opportunities]), 200


@ong_bp.route("/opportunities", methods=["POST"])
@jwt_required()
def create_opportunity():
    _identity, org, error = require_ong()
    if error:
        return error
    if not org:
        return jsonify({"error": "Cadastre os dados da sua ONG antes de publicar vagas"}), 400

    data = request.get_json() or {}
    required = ["title", "description", "category", "date", "time", "location", "slots"]
    if not all(k in data and data[k] not in (None, "") for k in required):
        return jsonify({"error": "Todos os campos obrigatórios devem ser preenchidos"}), 400

    opportunity = Opportunity(
        org_id=org.id,
        title=data["title"],
        description=data["description"],
        category=data["category"],
        date=data_futura(data["date"], "A data da vaga"),
        time=data["time"],
        location=data["location"],
        slots=vagas(data["slots"]),
        requirements=data.get("requirements", ""),
    )
    db.session.add(opportunity)
    for user in User.query.filter_by(role="user").all():
        add_notification(f"Nova oportunidade: {opportunity.title}", user_id=user.id)
    db.session.commit()
    return jsonify({"message": "Vaga publicada com sucesso", "opportunity": opportunity.to_dict()}), 201


@ong_bp.route("/opportunities/<int:opp_id>", methods=["PUT"])
@jwt_required()
def update_opportunity(opp_id):
    _identity, org, error = require_ong()
    if error:
        return error
    opportunity = Opportunity.query.filter_by(id=opp_id, org_id=org.id if org else None).first()
    if not opportunity:
        return jsonify({"error": "Oportunidade não encontrada nesta ONG"}), 404

    data = request.get_json() or {}
    for field in ["title", "description", "category", "time", "location", "requirements", "status"]:
        if field in data:
            setattr(opportunity, field, data[field])
    if "date" in data:
        opportunity.date = data_futura(data["date"], "A data da vaga", atual=opportunity.date)
    if "slots" in data:
        opportunity.slots = vagas(data["slots"])
    db.session.commit()
    return jsonify({"opportunity": opportunity.to_dict()}), 200


@ong_bp.route("/opportunities/<int:opp_id>", methods=["DELETE"])
@jwt_required()
def delete_opportunity(opp_id):
    _identity, org, error = require_ong()
    if error:
        return error
    opportunity = Opportunity.query.filter_by(id=opp_id, org_id=org.id if org else None).first()
    if not opportunity:
        return jsonify({"error": "Oportunidade não encontrada nesta ONG"}), 404
    db.session.delete(opportunity)
    db.session.commit()
    return jsonify({"message": "Oportunidade removida"}), 200
