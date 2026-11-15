"""Rotas do Assistente de Escrita com IA (somente contas de ONG).

GET  /api/ong/ia/status    -> diz se a IA está configurada no servidor
POST /api/ong/ia/escrever  -> {tarefa, texto, canal?, tom?}
                              devolve {texto, alteracoes, dicas, modelo, uso}
POST /api/ong/ia/cadastro  -> {tarefa, campo, texto, contexto?}  SEM login:
                              ajuda a escrever os textos na tela "Cadastrar
                              minha ONG", antes de a conta existir. Limitada
                              por IP para ninguém gastar a cota da IA.
"""

import time
from threading import Lock

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from authz import require_ong
from ia_service import (
    IAErro,
    gerar_texto,
    gerar_texto_cadastro,
    ia_configurada,
    validar_pedido,
    validar_pedido_cadastro,
)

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


# ---------- Ajuda da IA no cadastro (sem login) ----------

LIMITE_CADASTRO = 10        # pedidos...
JANELA_CADASTRO = 60 * 60   # ...por hora, por endereço IP
_pedidos: dict[str, list[float]] = {}
_trava = Lock()


def _pode_usar(ip: str) -> bool:
    """Janela deslizante: conta só os pedidos da última hora deste IP."""
    agora = time.time()
    with _trava:
        recentes = [t for t in _pedidos.get(ip, []) if agora - t < JANELA_CADASTRO]
        if len(recentes) >= LIMITE_CADASTRO:
            _pedidos[ip] = recentes
            return False
        recentes.append(agora)
        _pedidos[ip] = recentes
        return True


def limpar_limite_cadastro() -> None:
    """Usado pelos testes, para um teste não interferir no outro."""
    with _trava:
        _pedidos.clear()


@ia_bp.route("/cadastro", methods=["POST"])
def ajudar_cadastro():
    try:
        pedido = validar_pedido_cadastro(request.get_json() or {})
    except IAErro as erro:
        return jsonify({"error": erro.mensagem}), erro.status
    # Conta o uso só depois de validar: um pedido recusado não gasta a cota.
    if not _pode_usar(request.remote_addr or "?"):
        return jsonify({"error": "Você usou a ajuda da IA muitas vezes seguidas. Tente de novo mais tarde."}), 429
    try:
        return jsonify(gerar_texto_cadastro(pedido)), 200
    except IAErro as erro:
        return jsonify({"error": erro.mensagem}), erro.status
