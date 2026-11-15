"""Autenticação e dados da conta logada.

GET/POST aqui respondem sem prefixo /api, como /auth/login, para manter
o que já existia no app.py. O token JWT vai no header:
Authorization: Bearer <access_token>
"""

import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_

import limite_login
from authz import current_user, make_token
from models import Favorite, Notification, Organization, User, db

auth_bp = Blueprint("auth", __name__)

# Validação feita AQUI, no backend: a do formulário pode ser pulada por quem
# chama a API direto. Formato simples: algo@dominio.algo, sem espaços.
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SENHA_MINIMA = 6


def email_valido(email: str) -> bool:
    return bool(EMAIL_RE.match(email)) and len(email) <= 120


@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    required_fields = ["name", "email", "password", "city", "role"]
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Campos obrigatórios ausentes"}), 400

    if data["role"] not in ["user", "ong"]:
        return jsonify({"error": "Papel inválido. Escolha 'user' ou 'ong'"}), 400

    email = str(data["email"]).strip().lower()
    if not email_valido(email):
        return jsonify({"error": "Informe um e-mail válido, como nome@exemplo.com"}), 400
    if len(str(data["password"])) < SENHA_MINIMA:
        return jsonify({"error": f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres"}), 400
    if not str(data["name"]).strip() or not str(data["city"]).strip():
        return jsonify({"error": "Preencha nome e cidade"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "E-mail já cadastrado"}), 409

    user = User(
        name=data["name"].strip(),
        email=email,
        role=data["role"],
        city=data["city"].strip(),
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "message": "Conta criada com sucesso",
        "access_token": make_token(user),
        "user": user.to_dict(),
    }), 201


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    ip = request.remote_addr or "?"

    espera = limite_login.segundos_bloqueado(email, ip)
    if espera:
        minutos = (espera + 59) // 60
        return jsonify({"error": f"Muitas tentativas de login. Tente de novo em {minutos} min."}), 429

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        limite_login.registrar_falha(email, ip)
        return jsonify({"error": "E-mail ou senha incorretos."}), 401

    limite_login.limpar(email, ip)
    return jsonify({"access_token": make_token(user), "user": user.to_dict()}), 200


@auth_bp.route("/auth/me", methods=["GET"])
@jwt_required()
def get_current_user():
    user = current_user()
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    return jsonify(user.to_dict()), 200


@auth_bp.route("/auth/me", methods=["PUT"])
@jwt_required()
def update_current_user():
    user = current_user()
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404

    data = request.get_json() or {}
    if "email" in data:
        email = str(data["email"]).strip().lower()
        if not email_valido(email):
            return jsonify({"error": "Informe um e-mail válido, como nome@exemplo.com"}), 400
        taken = User.query.filter(User.email == email, User.id != user.id).first()
        if taken:
            return jsonify({"error": "Este e-mail já está em uso."}), 409
        user.email = email
    if "name" in data:
        user.name = data["name"].strip()
    if "city" in data:
        user.city = data["city"].strip()
    if "photo" in data:
        user.photo = data["photo"]
    if "notifications" in data:
        user.notifications_enabled = bool(data["notifications"])

    db.session.commit()
    return jsonify(user.to_dict()), 200


@auth_bp.route("/auth/password", methods=["PUT"])
@jwt_required()
def change_password():
    user = current_user()
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    password = (request.get_json() or {}).get("password", "")
    if len(password) < SENHA_MINIMA:
        return jsonify({"error": f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres"}), 400
    user.set_password(password)
    db.session.commit()
    return jsonify({"message": "Senha atualizada"}), 200


@auth_bp.route("/api/me/notifications", methods=["GET"])
@jwt_required()
def list_notifications():
    user = current_user()
    org = Organization.query.filter_by(user_id=user.id).first()
    query = Notification.query.filter(
        or_(Notification.user_id == user.id, Notification.org_id == (org.id if org else -1))
    ).order_by(Notification.created_at.desc())
    return jsonify([item.to_dict() for item in query.all()]), 200


@auth_bp.route("/api/me/notifications/read", methods=["POST"])
@jwt_required()
def mark_notifications_read():
    user = current_user()
    org = Organization.query.filter_by(user_id=user.id).first()
    query = Notification.query.filter(
        or_(Notification.user_id == user.id, Notification.org_id == (org.id if org else -1))
    )
    for item in query.all():
        item.read = True
    db.session.commit()
    return jsonify({"message": "Notificações marcadas como lidas"}), 200


@auth_bp.route("/api/me/favorites", methods=["GET"])
@jwt_required()
def list_favorites():
    user = current_user()
    favorites = Favorite.query.filter_by(user_id=user.id).all()
    orgs = [db.session.get(Organization, item.org_id) for item in favorites]
    return jsonify([org.to_dict() for org in orgs if org]), 200


@auth_bp.route("/api/me/favorites/<int:org_id>", methods=["POST"])
@jwt_required()
def add_favorite(org_id):
    user = current_user()
    org = db.session.get(Organization, org_id)
    if not org:
        return jsonify({"error": "ONG não encontrada"}), 404
    existing = Favorite.query.filter_by(user_id=user.id, org_id=org_id).first()
    if existing:
        return jsonify({"message": "ONG já estava nos favoritos", "org": org.to_dict()}), 200
    db.session.add(Favorite(user_id=user.id, org_id=org_id))
    db.session.commit()
    return jsonify({"message": "ONG favoritada", "org": org.to_dict()}), 201


@auth_bp.route("/api/me/favorites/<int:org_id>", methods=["DELETE"])
@jwt_required()
def remove_favorite(org_id):
    user = current_user()
    favorite = Favorite.query.filter_by(user_id=user.id, org_id=org_id).first()
    if favorite:
        db.session.delete(favorite)
        db.session.commit()
    return jsonify({"message": "ONG removida dos favoritos"}), 200
