"""Selo "Apoiador SETHO": pedidos das pessoas e área da equipe.

Pessoa logada (usuário ou ONG):
  GET  /api/apoio/pedido          -> o último pedido de selo da conta (ou null)
  POST /api/apoio/pedido          -> {email}: "já apoiei no Apoia.se com este e-mail"

Equipe SETHO (contas com is_admin):
  GET  /api/admin/pedidos?status=pendente   -> pedidos para conferir
  PUT  /api/admin/pedidos/<id>              -> {status: "aprovado" | "recusado"}
  GET  /api/admin/contas?busca=texto        -> contas por e-mail ou nome
  PUT  /api/admin/contas/<id>/selo          -> {supporter: true | false}

O SETHO não consulta o Apoia.se: quem confere o apoio é a equipe, no painel
da campanha. Aprovar ou dar o selo avisa a pessoa por notificação.
"""

import re
from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_

from authz import current_user, require_admin
from models import (
    PEDIDO_APROVADO,
    PEDIDO_PENDENTE,
    PEDIDO_RECUSADO,
    Organization,
    SupporterRequest,
    User,
    add_notification,
    db,
)

apoio_bp = Blueprint("apoio", __name__, url_prefix="/api")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------- pessoa logada ----------

@apoio_bp.route("/apoio/pedido", methods=["GET"])
@jwt_required()
def meu_pedido():
    user = current_user()
    pedido = (
        SupporterRequest.query.filter_by(user_id=user.id)
        .order_by(SupporterRequest.created_at.desc(), SupporterRequest.id.desc())
        .first()
    )
    return jsonify(pedido.to_dict() if pedido else None), 200


@apoio_bp.route("/apoio/pedido", methods=["POST"])
@jwt_required()
def pedir_selo():
    user = current_user()
    if user.supporter:
        return jsonify({"error": "Sua conta já tem o selo Apoiador SETHO. Obrigado!"}), 400
    email = str((request.get_json(silent=True) or {}).get("email") or "").strip().lower()
    if not EMAIL_RE.match(email) or len(email) > 120:
        return jsonify({"error": "Informe o e-mail que você usou no Apoia.se."}), 400
    if SupporterRequest.query.filter_by(user_id=user.id, status=PEDIDO_PENDENTE).first():
        return jsonify({"error": "Você já tem um pedido em análise. Aguarde a equipe SETHO."}), 409

    pedido = SupporterRequest(user_id=user.id, apoia_email=email)
    db.session.add(pedido)
    db.session.commit()
    return jsonify(pedido.to_dict()), 201


# ---------- equipe SETHO ----------

def _dar_selo(user: User, dar: bool) -> None:
    user.supporter = dar
    if dar:
        add_notification(
            "Você recebeu o selo Apoiador SETHO. Obrigado por ajudar a manter a plataforma!",
            user_id=user.id,
        )


@apoio_bp.route("/admin/pedidos", methods=["GET"])
@jwt_required()
def listar_pedidos():
    _equipe, error = require_admin()
    if error:
        return error
    status = request.args.get("status", PEDIDO_PENDENTE)
    query = SupporterRequest.query
    if status != "todos":
        query = query.filter_by(status=status)
    pedidos = query.order_by(SupporterRequest.created_at.desc(), SupporterRequest.id.desc()).limit(100).all()
    return jsonify([p.to_dict(para_equipe=True) for p in pedidos]), 200


@apoio_bp.route("/admin/pedidos/<int:pedido_id>", methods=["PUT"])
@jwt_required()
def revisar_pedido(pedido_id):
    _equipe, error = require_admin()
    if error:
        return error
    pedido = db.session.get(SupporterRequest, pedido_id)
    if not pedido:
        return jsonify({"error": "Pedido não encontrado"}), 404
    if pedido.status != PEDIDO_PENDENTE:
        return jsonify({"error": "Este pedido já foi analisado."}), 409

    status = (request.get_json(silent=True) or {}).get("status")
    if status == PEDIDO_APROVADO:
        _dar_selo(pedido.user, True)
    elif status == PEDIDO_RECUSADO:
        add_notification(
            "Não encontramos o seu apoio no Apoia.se com o e-mail informado. "
            "Confira o e-mail e faça um novo pedido, ou fale com a equipe SETHO.",
            user_id=pedido.user_id,
        )
    else:
        return jsonify({"error": "Status inválido"}), 400
    pedido.status = status
    pedido.reviewed_at = datetime.utcnow()
    db.session.commit()
    return jsonify(pedido.to_dict(para_equipe=True)), 200


@apoio_bp.route("/admin/contas", methods=["GET"])
@jwt_required()
def buscar_contas():
    _equipe, error = require_admin()
    if error:
        return error
    busca = (request.args.get("busca") or "").strip()
    if len(busca) < 3:
        return jsonify({"error": "Digite pelo menos 3 letras do e-mail ou do nome."}), 400
    like = f"%{busca}%"
    contas = (
        User.query.outerjoin(Organization, Organization.user_id == User.id)
        .filter(or_(User.email.ilike(like), User.name.ilike(like), Organization.name.ilike(like)))
        .order_by(User.name)
        .limit(20)
        .all()
    )
    resposta = []
    for user in contas:
        org = Organization.query.filter_by(user_id=user.id).first()
        resposta.append({
            "id": user.id,
            "name": org.name if org else user.name,
            "email": user.email,
            "role": user.role,
            "supporter": bool(user.supporter),
        })
    return jsonify(resposta), 200


@apoio_bp.route("/admin/contas/<int:user_id>/selo", methods=["PUT"])
@jwt_required()
def mudar_selo(user_id):
    _equipe, error = require_admin()
    if error:
        return error
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "Conta não encontrada"}), 404
    dar = (request.get_json(silent=True) or {}).get("supporter")
    if not isinstance(dar, bool):
        return jsonify({"error": "Informe supporter: true ou false"}), 400
    if dar != bool(user.supporter):
        _dar_selo(user, dar)
        # Um pedido pendente desta conta fica resolvido junto.
        for pedido in SupporterRequest.query.filter_by(user_id=user.id, status=PEDIDO_PENDENTE):
            pedido.status = PEDIDO_APROVADO if dar else PEDIDO_RECUSADO
            pedido.reviewed_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"id": user.id, "supporter": bool(user.supporter)}), 200
