"""Autenticação e dados da conta logada."""

import hashlib
import hmac
import re
import secrets
import threading
import time
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

import limite_login
from email_service import enviar_email, provedores_configurados
from google_login import google_configurado, verificar_credencial
from confirmacao_email import confirmacao_ligada, conferir_codigo, filtrar_email, novo_codigo, sugestao
from sms_service import celular, enviar_codigo_sms, sms_configurado
from whatsapp_service import enviar_codigo_whatsapp, whatsapp_disponivel
from validacao import DadoInvalido, cep, cnpj, cpf, nome_pessoa, senha_forte, uf, whatsapp
from authz import current_user, make_token
from exclusao import excluir_conta
from models import Favorite, Notification, Organization, PasswordResetToken, User, db

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def email_valido(email: str) -> bool:
    return bool(EMAIL_RE.match(email)) and len(email) <= 120


@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    google = verificar_credencial(data["google_credential"]) if data.get("google_credential") else None
    required_fields = ["name", "city", "state", "cep", "phone", "role"]
    if not google:
        required_fields += ["email", "password"]
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Campos obrigatórios ausentes"}), 400

    if data["role"] not in ["user", "ong"]:
        return jsonify({"error": "Papel inválido. Escolha 'user' ou 'ong'"}), 400

    email = google["email"] if google else str(data["email"]).strip().lower()
    if not email_valido(email):
        return jsonify({"error": "Informe um e-mail válido, como nome@exemplo.com"}), 400
    if not google:
        senha_forte(data["password"])
    nome = nome_pessoa(data["name"])
    if not str(data["city"]).strip():
        return jsonify({"error": "Preencha a cidade"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "E-mail já cadastrado"}), 409
    if google and User.query.filter_by(google_sub=google["sub"]).first():
        return jsonify({"error": "Esta conta Google já está cadastrada. Use Entrar com Google."}), 409
    if not google:
        # E-mail temporário ou domínio que não recebe e-mail: recusado. Depois,
        # a pessoa precisa confirmar o e-mail com o código enviado para ele.
        filtrar_email(email)
        if confirmacao_ligada():
            conferir_codigo(email, data.get("ticket"), data.get("codigo"))

    numero_cpf = None
    if data["role"] == "user":
        numero_cpf = cpf(data.get("cpf"))
        if User.query.filter_by(cpf=numero_cpf).first():
            return jsonify({"error": "Este CPF já tem uma conta no SETHO."}), 409
    else:
        numero_cnpj = cnpj(data.get("cnpj"))
        if Organization.query.filter_by(cnpj=numero_cnpj).first():
            return jsonify({"error": "Este CNPJ já está cadastrado no SETHO."}), 409

    user = User(
        name=nome,
        email=email,
        role=data["role"],
        city=data["city"].strip(),
        state=uf(data["state"]),
        cep=cep(data["cep"]),
        phone=whatsapp(data["phone"]),
        cpf=numero_cpf,
    )
    if google:
        user.google_sub = google["sub"]
    else:
        user.set_password(data["password"])
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "E-mail ou CPF já cadastrado."}), 409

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


@auth_bp.route("/auth/google/config", methods=["GET"])
def google_config():
    """Diz ao site se o botão "Entrar com Google" deve aparecer."""
    return jsonify({"enabled": google_configurado()}), 200


@auth_bp.route("/auth/google", methods=["POST"])
def login_google():
    """Entrar com Google."""
    data = request.get_json(silent=True) or {}
    google = verificar_credencial(data.get("credential"))

    user = User.query.filter_by(google_sub=google["sub"]).first()
    if not user:
        user = User.query.filter_by(email=google["email"]).first()
        if user:
            if user.google_sub:
                return jsonify({"error": "Esta conta do SETHO já está ligada a outra conta Google."}), 409
            user.google_sub = google["sub"]
            db.session.commit()
    if not user:
        return jsonify({
            "needs_registration": True,
            "name": google["name"],
            "email": google["email"],
        }), 200

    limite_login.limpar(user.email, request.remote_addr or "?")
    return jsonify({"access_token": make_token(user), "user": user.to_dict()}), 200


@auth_bp.route("/auth/me", methods=["GET"])
@jwt_required()
def get_current_user():
    user = current_user()
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    return jsonify(user.to_dict()), 200


@auth_bp.route("/auth/me", methods=["DELETE"])
@jwt_required()
def delete_account():
    """Exclui a própria conta (direito de eliminação da LGPD)."""
    user = current_user()
    data = request.get_json(silent=True) or {}
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    if data.get("google_credential") and user.google_sub:
        if verificar_credencial(data["google_credential"])["sub"] != user.google_sub:
            return jsonify({"error": "Confirme com a mesma conta Google desta conta."}), 403
    elif not user.check_password(str(data.get("password") or "")):
        if not user.password_hash:
            return jsonify({"error": "Confirme com a sua conta Google para excluir."}), 403
        return jsonify({"error": "Senha incorreta. Confira e tente de novo."}), 403
    excluir_conta(user)
    db.session.commit()
    return jsonify({"message": "Sua conta foi excluída."}), 200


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
        user.name = nome_pessoa(data["name"])
    if "city" in data:
        user.city = data["city"].strip()
    if "state" in data:
        user.state = uf(data["state"])
    if "cep" in data:
        user.cep = cep(data["cep"])
    if "phone" in data:
        user.phone = whatsapp(data["phone"])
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
    password = senha_forte((request.get_json() or {}).get("password", ""))
    user.set_password(password)
    user.token_version = (user.token_version or 0) + 1
    db.session.commit()
    return jsonify({"message": "Senha atualizada", "access_token": make_token(user)}), 200

CODIGO_VALIDADE = timedelta(minutes=15)
CODIGO_MAX_ERROS = 5
CODIGO_INTERVALO = timedelta(seconds=60)
MENSAGEM_ENVIADO = (
    "Se houver uma conta com este e-mail, enviamos um código de 6 dígitos. "
    "Confira também a caixa de spam."
)
MENSAGEM_ENVIADO_SMS = (
    "Se houver uma conta com este e-mail, enviamos um código de 6 dígitos por SMS para o "
    "celular cadastrado nela. Se a conta não tiver celular, o código vai para o e-mail."
)
MENSAGEM_ENVIADO_WHATSAPP = (
    "Se houver uma conta com este e-mail, enviamos um código de 6 dígitos para o "
    "WhatsApp cadastrado nela. Se a conta não tiver WhatsApp, o código vai para o e-mail."
)


def _hash_codigo(user_id: int, codigo: str) -> str:
    """O banco guarda só o hash."""
    return hashlib.sha256(f"{user_id}:{codigo}".encode()).hexdigest()


def _codigo_ativo(user_id: int):
    agora = datetime.utcnow()
    return (PasswordResetToken.query
            .filter(PasswordResetToken.user_id == user_id,
                    PasswordResetToken.used_at.is_(None),
                    PasswordResetToken.expires_at > agora)
            .order_by(PasswordResetToken.created_at.desc())
            .first())


@auth_bp.route("/auth/canais-recuperacao", methods=["GET"])
def canais_recuperacao():
    """Formas de receber o código que este servidor consegue usar agora."""
    return jsonify({"email": True, "sms": sms_configurado(), "whatsapp": whatsapp_disponivel()}), 200


@auth_bp.route("/auth/forgot", methods=["POST"])
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    if not email_valido(email):
        return jsonify({"error": "Informe um e-mail válido, como nome@exemplo.com"}), 400
    canal = str(data.get("canal") or "email").strip().lower()
    if canal not in ("email", "sms", "whatsapp"):
        return jsonify({"error": "Escolha receber o código por e-mail, SMS ou WhatsApp."}), 400
    mensagem = {
        "email": MENSAGEM_ENVIADO,
        "sms": MENSAGEM_ENVIADO_SMS,
        "whatsapp": MENSAGEM_ENVIADO_WHATSAPP,
    }[canal]

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": mensagem}), 200

    agora = datetime.utcnow()
    anterior = _codigo_ativo(user.id)
    if anterior and agora - anterior.created_at < CODIGO_INTERVALO:
        return jsonify({"message": mensagem}), 200

    PasswordResetToken.query.filter_by(user_id=user.id, used_at=None).update({"used_at": agora})

    codigo = f"{secrets.randbelow(1_000_000):06d}"
    db.session.add(PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_codigo(user.id, codigo),
        expires_at=agora + CODIGO_VALIDADE,
        created_at=agora,
    ))
    db.session.commit()

    minutos = int(CODIGO_VALIDADE.total_seconds() // 60)
    texto = (
        f"Olá, {user.name}!\n\n"
        f"Seu código para criar uma nova senha no SETHO é: {codigo}\n\n"
        f"Ele vale por {minutos} minutos e só pode ser usado uma vez.\n"
        "Se não foi você que pediu, ignore este e-mail: sua senha continua a mesma."
    )
    html = (
        f"<p>Olá, {user.name}!</p>"
        f"<p>Seu código para criar uma nova senha no SETHO é:</p>"
        f"<p style='font-size:28px;font-weight:bold;letter-spacing:6px;color:#11553b'>{codigo}</p>"
        f"<p>Ele vale por {minutos} minutos e só pode ser usado uma vez.</p>"
        "<p>Se não foi você que pediu, ignore este e-mail: sua senha continua a mesma.</p>"
    )
    if canal == "sms" and celular(user.phone):
        enviar_codigo_sms(user.phone, codigo, user.name, minutos)
    elif canal == "whatsapp" and user.phone:
        enviar_codigo_whatsapp(user.phone, codigo, user.name, minutos)
    else:
        enviar_email(user.email, "Seu código de recuperação de senha - SETHO", texto, html)
    return jsonify({"message": mensagem}), 200


@auth_bp.route("/auth/reset", methods=["POST"])
def reset_password():
    data = request.get_json() or {}
    email = str(data.get("email", "")).strip().lower()
    codigo = str(data.get("code", "")).strip()
    password = str(data.get("password", ""))
    invalido = jsonify({"error": "Código inválido ou expirado. Peça um novo código."}), 400

    senha_forte(password)

    user = User.query.filter_by(email=email).first()
    token = _codigo_ativo(user.id) if user else None
    if not token:
        return invalido

    if not hmac.compare_digest(token.token_hash, _hash_codigo(user.id, codigo)):
        token.attempts = (token.attempts or 0) + 1
        if token.attempts >= CODIGO_MAX_ERROS:
            token.used_at = datetime.utcnow()
        db.session.commit()
        return invalido

    token.used_at = datetime.utcnow()
    user.set_password(password)
    user.token_version = (user.token_version or 0) + 1
    db.session.commit()
    limite_login.limpar(email, request.remote_addr or "?")
    return jsonify({"message": "Senha alterada. Entre com a nova senha."}), 200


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
    if not org or org.deactivated_at:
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


LIMITE_VERIFICACOES = 60          # consultas por endereço de internet...
JANELA_VERIFICACOES = 10 * 60     # ...a cada 10 minutos
_verificacoes: dict[str, list[float]] = {}
_trava_verificacoes = threading.Lock()


def _pode_verificar(ip: str) -> bool:
    """Limita as consultas de "já existe conta?" para ninguém testar CPFs em massa."""
    agora = time.time()
    with _trava_verificacoes:
        recentes = [t for t in _verificacoes.get(ip, []) if agora - t < JANELA_VERIFICACOES]
        if len(recentes) >= LIMITE_VERIFICACOES:
            _verificacoes[ip] = recentes
            return False
        recentes.append(agora)
        _verificacoes[ip] = recentes
        return True


def limpar_verificacoes() -> None:
    with _trava_verificacoes:
        _verificacoes.clear()
        _ultimo_codigo.clear()


@auth_bp.route("/auth/verificar-cadastro", methods=["POST"])
def verificar_cadastro():
    """Validação durante o cadastro: o CPF, CNPJ ou e-mail é válido e está livre?

    Responde {valido, disponivel, mensagem}. Sem login (a conta ainda não existe).
    """
    dados = request.get_json(silent=True) or {}
    campo = str(dados.get("campo") or "")
    valor = dados.get("valor")
    if campo not in ("cpf", "cnpj", "email"):
        return jsonify({"error": "Escolha cpf, cnpj ou email."}), 400
    if not _pode_verificar(request.remote_addr or "?"):
        return jsonify({"error": "Muitas verificações seguidas. Aguarde alguns minutos."}), 429

    def resposta(valido, disponivel, mensagem, dica=None):
        return jsonify({"valido": valido, "disponivel": disponivel, "mensagem": mensagem, "sugestao": dica}), 200

    if campo == "email":
        email = str(valor or "").strip().lower()
        if not email_valido(email):
            return resposta(False, None, "Informe um e-mail válido, como nome@exemplo.com")
        try:
            filtrar_email(email)
        except DadoInvalido as erro:
            return resposta(False, None, str(erro), sugestao(email))
        if User.query.filter_by(email=email).first():
            return resposta(True, False, "Este e-mail já tem uma conta no SETHO.")
        dica = sugestao(email)
        if dica:
            return resposta(True, True, f"Confira o e-mail: você quis dizer {dica}?", dica)
        return resposta(True, True, "E-mail válido e disponível.")
    try:
        numero = cpf(valor) if campo == "cpf" else cnpj(valor)
    except DadoInvalido as erro:
        return resposta(False, None, str(erro))
    if campo == "cpf":
        if User.query.filter_by(cpf=numero).first():
            return resposta(True, False, "Este CPF já tem uma conta no SETHO.")
        return resposta(True, True, "CPF válido e disponível.")
    if Organization.query.filter_by(cnpj=numero).first():
        return resposta(True, False, "Este CNPJ já está cadastrado no SETHO.")
    return resposta(True, True, "CNPJ válido e disponível.")


INTERVALO_CODIGO_CADASTRO = 60   # segundos entre dois envios para o mesmo e-mail
_ultimo_codigo: dict[str, float] = {}


@auth_bp.route("/auth/codigo-cadastro", methods=["POST"])
def codigo_cadastro():
    """Envia um código de 6 dígitos para confirmar o e-mail antes de criar a conta."""
    email = str((request.get_json(silent=True) or {}).get("email") or "").strip().lower()
    if not email_valido(email):
        return jsonify({"error": "Informe um e-mail válido, como nome@exemplo.com"}), 400
    filtrar_email(email)
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Este e-mail já tem uma conta no SETHO."}), 409
    if not confirmacao_ligada():
        # Confirmação desligada (EMAIL_CONFIRMAR_CADASTRO=0): nenhum e-mail é
        # enviado e o site cria a conta direto.
        return jsonify({"ticket": None, "dispensado": True, "mensagem": "Confirmação de e-mail dispensada."}), 200
    if not _pode_verificar(request.remote_addr or "?"):
        return jsonify({"error": "Muitas tentativas seguidas. Aguarde alguns minutos."}), 429
    agora = time.time()
    with _trava_verificacoes:
        espera = INTERVALO_CODIGO_CADASTRO - (agora - _ultimo_codigo.get(email, 0))
        if espera > 0:
            return jsonify({"error": f"Aguarde {int(espera) + 1} segundos para pedir um novo código."}), 429
        _ultimo_codigo[email] = agora
    codigo, ticket = novo_codigo(email)
    minutos = 15
    texto = (
        f"Olá!\n\nSeu código para confirmar o e-mail no SETHO é: {codigo}\n\n"
        f"Ele vale por {minutos} minutos. Se não foi você que pediu, ignore este e-mail."
    )
    html = (
        "<p>Olá!</p><p>Seu código para confirmar o e-mail no SETHO é:</p>"
        f"<p style='font-size:28px;font-weight:bold;letter-spacing:6px;color:#11553b'>{codigo}</p>"
        f"<p>Ele vale por {minutos} minutos. Se não foi você que pediu, ignore este e-mail.</p>"
    )
    enviado_por = enviar_email(email, "Confirme seu e-mail - SETHO", texto, html)
    if enviado_por == "terminal" and provedores_configurados():
        # Havia provedor configurado, mas todos falharam: a pessoa não receberia o código.
        with _trava_verificacoes:
            _ultimo_codigo.pop(email, None)
        return jsonify({"error": "Não conseguimos enviar o código agora. Tente de novo em alguns minutos."}), 503
    return jsonify({"ticket": ticket, "mensagem": f"Enviamos um código de 6 dígitos para {email}."}), 200


@auth_bp.route("/auth/cnpj-disponivel", methods=["POST"])
def cnpj_disponivel():
    """Etapa 1 do cadastro da ONG: o CNPJ é válido e ainda não foi usado?"""
    numero = cnpj((request.get_json(silent=True) or {}).get("cnpj"))
    if Organization.query.filter_by(cnpj=numero).first():
        return jsonify({"error": "Este CNPJ já está cadastrado no SETHO."}), 409
    return jsonify({"cnpj": numero, "disponivel": True}), 200
