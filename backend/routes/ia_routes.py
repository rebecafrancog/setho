"""Rotas do Assistente de Escrita com IA (somente contas de ONG).

GET  /api/ong/ia/status    -> diz se a IA está configurada no servidor
POST /api/ong/ia/escrever  -> {tarefa, texto, canal?, tom?}
                              devolve {texto, alteracoes, dicas, modelo, uso}
"""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from authz import require_ong
from ia_service import IAErro, gerar_texto, ia_configurada, validar_pedido

ia_bp = Blueprint("ia", __name__, url_prefix="/api/ong/ia")


@ia_bp.route("/status", methods=["GET"])
@jwt_required()
def status():
    return jsonify({"configurada": ia_configurada()}), 200


@ia_bp.route("/escrever", methods=["POST"])
@jwt_required()
def escrever():
    _identity, org, error = require_ong()
    if error:
        return error
    if not org:
        return jsonify({"error": "Cadastre os dados da sua ONG antes de usar o assistente"}), 404

    try:
        pedido = validar_pedido(request.get_json() or {})
        return jsonify(gerar_texto(pedido, org)), 200
    except IAErro as erro:
        return jsonify({"error": erro.mensagem}), erro.status
