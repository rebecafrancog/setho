"""Catálogo público: qualquer pessoa pode listar ONGs, vagas e necessidades.

Filtros vêm na query string, por exemplo:
GET /api/orgs?city=João Pessoa&category=Educação
"""

from flask import Blueprint, jsonify, request
from sqlalchemy.orm import selectinload

from models import Need, Opportunity, Organization, User

feed_bp = Blueprint("feed", __name__, url_prefix="/api")


@feed_bp.route("/orgs", methods=["GET"])
def get_organizations():
    category = request.args.get("category")
    city = request.args.get("city")
    district = request.args.get("district")
    search = request.args.get("q")

    # ONGs que excluíram a conta saem do catálogo.
    query = Organization.query.filter(Organization.deactivated_at.is_(None))
    if category:
        query = query.filter_by(category=category)
    if city:
        query = query.filter(Organization.city.ilike(f"%{city}%"))
    if district:
        query = query.filter(Organization.district.ilike(f"%{district}%"))
    if search:
        like = f"%{search}%"
        query = query.filter(
            Organization.name.ilike(like) | Organization.description.ilike(like)
        )

    orgs = query.all()
    # O selo "Apoiador" vem da conta dona de cada ONG. Carregar todas essas
    # contas numa consulta só evita uma ida ao banco por ONG no to_dict().
    # A lista precisa ficar guardada numa variável: a sessão do SQLAlchemy só
    # reaproveita objetos que ainda estão em uso.
    donas = User.query.filter(User.id.in_({org.user_id for org in orgs})).all() if orgs else []
    resposta = [org.to_dict() for org in orgs]
    del donas
    return jsonify(resposta), 200


@feed_bp.route("/orgs/<int:org_id>", methods=["GET"])
def get_organization(org_id):
    org = Organization.query.filter_by(id=org_id, deactivated_at=None).first_or_404()
    payload = org.to_dict()
    payload["needs"] = [item.to_dict() for item in org.needs]
    payload["projects"] = [item.to_dict() for item in org.projects]
    payload["opportunities"] = [item.to_dict() for item in org.opportunities]
    return jsonify(payload), 200


@feed_bp.route("/opportunities", methods=["GET"])
def get_opportunities():
    category = request.args.get("category")
    org_id = request.args.get("org_id", type=int)
    day = request.args.get("date")

    # selectinload: busca as inscrições de todas as vagas numa consulta só
    # (o to_dict() conta as inscrições para calcular as vagas livres).
    query = Opportunity.query.options(selectinload(Opportunity.registrations)).filter_by(status="Ativo")
    if category:
        query = query.filter_by(category=category)
    if org_id:
        query = query.filter_by(org_id=org_id)
    if day:
        query = query.filter_by(date=day)

    return jsonify([item.to_dict() for item in query.all()]), 200


@feed_bp.route("/opportunities/<int:opp_id>", methods=["GET"])
def get_opportunity(opp_id):
    opportunity = Opportunity.query.get_or_404(opp_id)
    payload = opportunity.to_dict()
    payload["organization"] = opportunity.organization.to_dict() if opportunity.organization else None
    return jsonify(payload), 200


@feed_bp.route("/needs", methods=["GET"])
def get_needs():
    org_id = request.args.get("org_id", type=int)
    query = Need.query.filter_by(status="Ativo")
    if org_id:
        query = query.filter_by(org_id=org_id)
    return jsonify([item.to_dict() for item in query.all()]), 200


@feed_bp.route("/needs/<int:need_id>", methods=["GET"])
def get_need(need_id):
    return jsonify(Need.query.get_or_404(need_id).to_dict()), 200
