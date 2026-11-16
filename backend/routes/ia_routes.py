"""Rotas do Assistente de Escrita com IA (somente contas de ONG).

GET  /api/ong/ia/status    -> diz se a IA está configurada no servidor
POST /api/ong/ia/escrever  -> {tarefa, texto, canal?, tom?}
                              devolve {texto, alteracoes, dicas, modelo, uso}
POST /api/ong/ia/cadastro  -> {tarefa, campo, texto, contexto?}  SEM login:
                              ajuda a escrever os textos na tela "Cadastrar
                              minha ONG", antes de a conta existir. Limitada
                              por IP para ninguém gastar a cota da IA.
POST /api/ong/ia/campo     -> {tarefa, campo, texto}  ONG logada: a mesma
                              ajuda por campo, na tela "Editar minha ONG".
                              O contexto (nome, causa, cidade) vem do banco.
                              Limitada por ONG.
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

LIMITE_CADASTRO = 10        # pedidos por hora, por endereço IP (sem login)
LIMITE_PERFIL = 30          # pedidos por hora, por ONG logada
JANELA_CADASTRO = 60 * 60   # a janela dos dois limites: 1 hora
_pedidos: dict[str, list[float]] = {}
_trava = Lock()


def _pode_usar(chave: str, limite: int = LIMITE_CADASTRO) -> bool:
    """Janela deslizante: conta só os pedidos da última hora desta chave.

    A chave é "ip:<endereço>" no cadastro (sem login) e "org:<id>" para a
    ONG logada, assim um limite não interfere no outro.
    """
    agora = time.time()
    with _trava:
        recentes = [t for t in _pedidos.get(chave, []) if agora - t < JANELA_CADASTRO]
        if len(recentes) >= limite:
            _pedidos[chave] = recentes
            return False
        recentes.append(agora)
        _pedidos[chave] = recentes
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
    if not _pode_usar("ip:" + (request.remote_addr or "?")):
        return jsonify({"error": "Você usou a ajuda da IA muitas vezes seguidas. Tente de novo mais tarde."}), 429
    try:
        return jsonify(gerar_texto_cadastro(pedido)), 200
    except IAErro as erro:
        return jsonify({"error": erro.mensagem}), erro.status


# ---------- Ajuda por campo na tela "Editar minha ONG" (com login) ----------

@ia_bp.route("/campo", methods=["POST"])
@jwt_required()
def ajudar_perfil():
    _identity, org, error = require_ong()
    if error:
        return error
    if not org:
        return jsonify({"error": "Cadastre os dados da sua ONG antes de usar a IA"}), 404

    dados = request.get_json(silent=True)
    dados = dict(dados) if isinstance(dados, dict) else {}
    # O contexto vem do banco, e não do navegador: a IA escreve com os dados
    # reais da ONG (e ninguém consegue trocar o nome da ONG no pedido).
    dados["contexto"] = {"nome": org.name, "causa": org.category, "cidade": org.city, "estado": org.state}
    try:
        pedido = validar_pedido_cadastro(dados)
    except IAErro as erro:
        return jsonify({"error": erro.mensagem}), erro.status
    if not _pode_usar(f"org:{org.id}", LIMITE_PERFIL):
        return jsonify({
            "error": f"Sua ONG usou a ajuda da IA {LIMITE_PERFIL} vezes na última hora. Tente de novo mais tarde."
        }), 429
    try:
        return jsonify(gerar_texto_cadastro(pedido)), 200
    except IAErro as erro:
        return jsonify({"error": erro.mensagem}), erro.status
