from datetime import timedelta

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from sqlalchemy import text

from config import JWT_SECRET_KEY, database_uri, engine_options
from models import db
from routes.auth_routes import auth_bp
from routes.doacao_routes import donation_bp
from routes.feed import feed_bp
from routes.ia_routes import ia_bp
from routes.ong import ong_bp
from routes import ong_routes  # noqa: F401  anexa necessidades/projetos ao mesmo Blueprint
from routes.projeto_routes import project_bp
from routes.volunteer import volunteer_bp

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = database_uri()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = engine_options(app.config["SQLALCHEMY_DATABASE_URI"])
app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=7)

db.init_app(app)
# Flask-Migrate (Alembic): o esquema do banco é versionado na pasta migrations/.
# Criar/atualizar as tabelas: flask --app app db upgrade
migrate = Migrate(app, db)
JWTManager(app)
CORS(app)

app.register_blueprint(auth_bp)
app.register_blueprint(feed_bp)
app.register_blueprint(ong_bp)
app.register_blueprint(volunteer_bp)
app.register_blueprint(donation_bp)
app.register_blueprint(project_bp)
app.register_blueprint(ia_bp)


@app.route("/health", methods=["GET"])
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception as exc:
        db.session.rollback()
        return jsonify({"status": "error", "database": str(exc)}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
