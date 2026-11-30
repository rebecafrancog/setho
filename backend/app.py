import os
from datetime import timedelta

import click
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix

from authz import token_revogado
from config import JWT_SECRET_KEY, confiar_no_proxy, database_uri, engine_options, origens_cors
from models import Organization, User, db
from validacao import DadoInvalido
from routes.auth_routes import auth_bp
from routes.doacao_routes import donation_bp
from routes.feed import feed_bp
from routes.ia_routes import ia_bp
from routes.ong import ong_bp
from routes import ong_routes  
from routes.projeto_routes import project_bp
from routes.volunteer import volunteer_bp
from routes.apoio_routes import apoio_bp

app = Flask(__name__)
if confiar_no_proxy():
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_uri()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = engine_options(app.config["SQLALCHEMY_DATABASE_URI"])
app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=7)
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024

db.init_app(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)
jwt.token_in_blocklist_loader(token_revogado)


@jwt.revoked_token_loader
def sessao_encerrada(_jwt_header, _jwt_payload):
    return jsonify({"error": "Sua sessão foi encerrada. Entre novamente."}), 401

CORS(app, origins=origens_cors())

app.register_blueprint(auth_bp)
app.register_blueprint(feed_bp)
app.register_blueprint(ong_bp)
app.register_blueprint(volunteer_bp)
app.register_blueprint(donation_bp)
app.register_blueprint(project_bp)
app.register_blueprint(ia_bp)
app.register_blueprint(apoio_bp)


@app.errorhandler(413)
def pedido_grande_demais(_erro):
    """Resposta em JSON (o padrão do Flask é uma página HTML) para o frontend conseguir mostrar a mensagem."""
    return jsonify({"error": "Os dados enviados são grandes demais. Use imagens de até 2 MB."}), 413


@app.errorhandler(DadoInvalido)
def dado_invalido(erro):
    db.session.rollback()
    return jsonify({"error": str(erro)}), 400


@app.route("/health", methods=["GET"])
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception as exc:
        db.session.rollback()
        return jsonify({"status": "error", "database": str(exc)}), 500


@app.cli.command("apoiador")
@click.argument("email")
@click.option("--remover", is_flag=True, help="Tira o selo em vez de dar.")
def apoiador(email, remover):
    """Dá (ou tira, com --remover) o selo "Apoiador SETHO" de uma conta."""
    user = User.query.filter(db.func.lower(User.email) == email.strip().lower()).first()
    if not user:
        raise click.ClickException(f"Nenhuma conta com o e-mail {email}.")

    user.supporter = not remover
    db.session.commit()

    org = Organization.query.filter_by(user_id=user.id).first()
    quem = f"a ONG {org.name}" if org else f"{user.name} ({'ONG' if user.role == 'ong' else 'usuário'})"
    estado = "removido de" if remover else "dado a"
    click.echo(f'Selo "Apoiador SETHO" {estado} {quem}, conta {user.email}.')


@app.cli.command("admin")
@click.argument("email")
@click.option("--remover", is_flag=True, help="Tira a conta da equipe SETHO.")
def admin(email, remover):
    """Coloca (ou tira, com --remover) uma conta na equipe SETHO."""
    user = User.query.filter(db.func.lower(User.email) == email.strip().lower()).first()
    if not user:
        raise click.ClickException(f"Nenhuma conta com o e-mail {email}.")
    user.is_admin = not remover
    db.session.commit()
    estado = "saiu da" if remover else "agora faz parte da"
    click.echo(f"A conta {user.email} ({user.name}) {estado} equipe SETHO.")

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG") == "1"
    app.run(debug=debug, host="127.0.0.1", port=5000)
