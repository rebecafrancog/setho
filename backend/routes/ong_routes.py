"""Continuação da área da ONG: necessidades, projetos, inscritos e doações.

Usa o mesmo Blueprint de ong.py. O app precisa importar este arquivo
para essas rotas existirem.
"""

from flask import jsonify, request
from flask_jwt_extended import jwt_required

from authz import require_ong
from models import (
    DOACAO_CONFIRMADA,
    DOACAO_NAO_RECEBIDA,
    DOACAO_PENDENTE,
    Donation,
    Need,
    Project,
    Registration,
    add_notification,
    db,
)
from routes.doacao_routes import confirmar_doacao
from routes.ong import ong_bp
from validacao import meta, prazo_opcional


def _own_org():
    identity, org, error = require_ong()
    if error:
        return None, error
    if not org:
        return None, (jsonify({"error": "Cadastre os dados da sua ONG"}), 404)
    return org, None


@ong_bp.route("/needs", methods=["GET"])
@jwt_required()
def list_own_needs():
    org, error = _own_org()
    if error:
        return error
    return jsonify([item.to_dict() for item in org.needs]), 200


@ong_bp.route("/needs", methods=["POST"])
@jwt_required()
def create_need():
    org, error = _own_org()
    if error:
        return error
    data = request.get_json() or {}
    required = ["title", "description", "goal", "category"]
    if not all(data.get(field) not in (None, "") for field in required):
        return jsonify({"error": "Preencha título, descrição, meta e categoria"}), 400

    need = Need(
        org_id=org.id,
        title=data["title"],
        description=data["description"],
        goal=meta(data["goal"]),
        deadline=prazo_opcional(data.get("deadline")),
        category=data["category"],
        image_url=data.get("image") or "/setho.jpeg",
    )
    db.session.add(need)
    db.session.commit()
    return jsonify({"message": "Necessidade publicada", "need": need.to_dict()}), 201


@ong_bp.route("/needs/<int:need_id>", methods=["PUT"])
@jwt_required()
def update_need(need_id):
    org, error = _own_org()
    if error:
        return error
    need = Need.query.filter_by(id=need_id, org_id=org.id).first()
    if not need:
        return jsonify({"error": "Necessidade não encontrada nesta ONG"}), 404
    data = request.get_json() or {}
    for field in ["title", "description", "category", "status"]:
        if field in data:
            setattr(need, field, data[field])
    if "deadline" in data:
        need.deadline = prazo_opcional(data["deadline"], atual=need.deadline)
    if "goal" in data:
        need.goal = meta(data["goal"])
    if "image" in data:
        need.image_url = data["image"]
    db.session.commit()
    return jsonify({"need": need.to_dict()}), 200


@ong_bp.route("/needs/<int:need_id>", methods=["DELETE"])
@jwt_required()
def delete_need(need_id):
    org, error = _own_org()
    if error:
        return error
    need = Need.query.filter_by(id=need_id, org_id=org.id).first()
    if not need:
        return jsonify({"error": "Necessidade não encontrada nesta ONG"}), 404
    db.session.delete(need)
    db.session.commit()
    return jsonify({"message": "Necessidade removida"}), 200


@ong_bp.route("/projects", methods=["GET"])
@jwt_required()
def list_own_projects():
    org, error = _own_org()
    if error:
        return error
    return jsonify([item.to_dict() for item in org.projects]), 200


@ong_bp.route("/projects", methods=["POST"])
@jwt_required()
def create_project():
    org, error = _own_org()
    if error:
        return error
    data = request.get_json() or {}
    required = ["title", "description", "goal"]
    if not all(data.get(field) not in (None, "") for field in required):
        return jsonify({"error": "Preencha título, descrição e meta"}), 400

    project = Project(
        org_id=org.id,
        title=data["title"],
        description=data["description"],
        objective=data.get("objective"),
        audience=data.get("audience"),
        goal=meta(data["goal"]),
        deadline=prazo_opcional(data.get("deadline")),
        image_url=data.get("image") or "/setho.jpeg",
    )
    db.session.add(project)
    db.session.commit()
    return jsonify({"message": "Projeto publicado", "project": project.to_dict()}), 201


@ong_bp.route("/projects/<int:project_id>", methods=["PUT"])
@jwt_required()
def update_project(project_id):
    org, error = _own_org()
    if error:
        return error
    project = Project.query.filter_by(id=project_id, org_id=org.id).first()
    if not project:
        return jsonify({"error": "Projeto não encontrado nesta ONG"}), 404
    data = request.get_json() or {}
    for field in ["title", "description", "objective", "audience", "status"]:
        if field in data:
            setattr(project, field, data[field])
    if "deadline" in data:
        project.deadline = prazo_opcional(data["deadline"], atual=project.deadline)
    if "goal" in data:
        project.goal = meta(data["goal"])
    if "image" in data:
        project.image_url = data["image"]
    db.session.commit()

    donors = Donation.query.filter_by(target_id=project.id, org_id=org.id).all()
    for donation in donors:
        add_notification(f"Atualização de projeto: {project.title}", user_id=donation.user_id)
    db.session.commit()
    return jsonify({"project": project.to_dict()}), 200


@ong_bp.route("/projects/<int:project_id>", methods=["DELETE"])
@jwt_required()
def delete_project(project_id):
    org, error = _own_org()
    if error:
        return error
    project = Project.query.filter_by(id=project_id, org_id=org.id).first()
    if not project:
        return jsonify({"error": "Projeto não encontrado nesta ONG"}), 404
    db.session.delete(project)
    db.session.commit()
    return jsonify({"message": "Projeto removido"}), 200


@ong_bp.route("/registrations", methods=["GET"])
@jwt_required()
def list_registrations():
    org, error = _own_org()
    if error:
        return error
    opp_ids = [item.id for item in org.opportunities]
    items = Registration.query.filter(Registration.opportunity_id.in_(opp_ids or [0])).all()
    return jsonify([item.to_dict() for item in items]), 200


@ong_bp.route("/registrations/<int:reg_id>", methods=["PUT"])
@jwt_required()
def update_registration(reg_id):
    org, error = _own_org()
    if error:
        return error
    registration = db.session.get(Registration, reg_id)
    if not registration or registration.opportunity.org_id != org.id:
        return jsonify({"error": "Inscrição não encontrada nesta ONG"}), 404
    status = (request.get_json() or {}).get("status")
    if status not in ["Inscrito", "Concluído", "Encerrado"]:
        return jsonify({"error": "Status inválido"}), 400
    registration.status = status
    db.session.commit()
    return jsonify(registration.to_dict()), 200


@ong_bp.route("/donations", methods=["GET"])
@jwt_required()
def list_received_donations():
    org, error = _own_org()
    if error:
        return error
    items = (
        Donation.query.filter_by(org_id=org.id)
        .order_by(Donation.created_at.desc())
        .all()
    )
    return jsonify([item.to_dict(com_doador=True) for item in items]), 200


@ong_bp.route("/donations/<int:donation_id>", methods=["PUT"])
@jwt_required()
def review_donation(donation_id):
    """A ONG confere o extrato do banco e diz se o Pix chegou.

    "confirmada": o valor passa a contar na meta e quem doou é avisado.
    "nao_recebida": nada soma; quem doou é avisado para falar com a ONG.
    Só doações pendentes podem ser revisadas, e uma única vez.
    """
    org, error = _own_org()
    if error:
        return error
    donation = Donation.query.filter_by(id=donation_id, org_id=org.id).first()
    if not donation:
        return jsonify({"error": "Doação não encontrada nesta ONG"}), 404
    if donation.status != DOACAO_PENDENTE:
        return jsonify({"error": "Esta doação já foi revisada."}), 409

    status = (request.get_json() or {}).get("status")
    if status == DOACAO_CONFIRMADA:
        confirmar_doacao(donation, org)
        texto = f"A {org.name} confirmou o recebimento da sua doação de R$ {donation.amount:.2f}. Obrigado!"
    elif status == DOACAO_NAO_RECEBIDA:
        donation.status = DOACAO_NAO_RECEBIDA
        texto = (
            f"A {org.name} não encontrou o Pix de R$ {donation.amount:.2f} no extrato. "
            "Se você pagou, fale com a ONG pelo WhatsApp da página dela."
        )
    else:
        return jsonify({"error": "Status inválido"}), 400

    if donation.user_id:
        add_notification(texto, user_id=donation.user_id)
    db.session.commit()
    return jsonify(donation.to_dict(com_doador=True)), 200
