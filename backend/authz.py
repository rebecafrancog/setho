from flask import jsonify
from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity

from models import Organization, User, db


def make_token(user: User) -> str:
    """O JWT guarda o id como texto. Papel, nome e versão vão em claims extras.

    "tv" (token version): quando a senha muda, user.token_version sobe e todo
    token com a versão antiga passa a ser recusado (ver token_revogado()).
    """
    return create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "name": user.name, "tv": user.token_version or 0},
    )


def token_revogado(_jwt_header, jwt_payload) -> bool:
    """Chamado pelo Flask-JWT-Extended em TODO pedido com token.

    True = token recusado: a conta não existe mais, ou a senha mudou depois
    que o token foi emitido (versão diferente).
    """
    user = db.session.get(User, int(jwt_payload["sub"]))
    return user is None or jwt_payload.get("tv", 0) != (user.token_version or 0)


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


def require_admin():
    """Só a equipe SETHO. Confere no banco (e não no token), para que tirar
    alguém da equipe valha na hora, sem esperar o token vencer."""
    user = current_user()
    if not user or not user.is_admin:
        return None, (jsonify({"error": "Acesso restrito à equipe SETHO"}), 403)
    return user, None

