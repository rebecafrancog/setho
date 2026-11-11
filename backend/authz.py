from flask import jsonify
from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity

from models import Organization, User, db


def make_token(user: User) -> str:
    """O JWT guarda o id como texto. Papel e nome vão em claims extras."""
    return create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "name": user.name},
    )


def current_identity():
    return {
        "id": int(get_jwt_identity()),
        "role": get_jwt().get("role"),
        "name": get_jwt().get("name"),
    }


def current_user():
    return db.session.get(User, current_identity()["id"])


def require_ong():
    identity = current_identity()
    if identity.get("role") != "ong":
        return None, None, (jsonify({"error": "Acesso restrito a contas do tipo ONG"}), 403)
    org = Organization.query.filter_by(user_id=identity["id"]).first()
    return identity, org, None


def require_user_role():
    identity = current_identity()
    if identity.get("role") != "user":
        return None, (jsonify({"error": "Entre com uma conta de usuário para esta ação"}), 403)
    return identity, None
