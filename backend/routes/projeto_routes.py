"""Projetos de arrecadação no catálogo público.

O cadastro (POST/PUT) fica nas rotas da ONG, porque só a organização
dona pode publicar. Aqui é só leitura.
"""

from flask import Blueprint, jsonify, request

from models import Project

project_bp = Blueprint("projects", __name__, url_prefix="/api")


@project_bp.route("/projects", methods=["GET"])
def list_projects():
    org_id = request.args.get("org_id", type=int)
    query = Project.query.filter_by(status="Ativo")
    if org_id:
        query = query.filter_by(org_id=org_id)
    return jsonify([item.to_dict() for item in query.all()]), 200


@project_bp.route("/projects/<int:project_id>", methods=["GET"])
def get_project(project_id):
    return jsonify(Project.query.get_or_404(project_id).to_dict()), 200
