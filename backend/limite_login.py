"""Limite de tentativas de login (proteção contra força bruta)."""

import time
from threading import Lock

MAX_FALHAS = 5
JANELA = 15 * 60

_falhas: dict[tuple[str, str], list[float]] = {}
_trava = Lock()


def _recentes(chave, agora):
    """Falhas dentro da janela; as antigas são descartadas."""
    lista = [t for t in _falhas.get(chave, []) if agora - t < JANELA]
    if lista:
        _falhas[chave] = lista
    else:
        _falhas.pop(chave, None)
    return lista


def segundos_bloqueado(email: str, ip: str) -> int:
    """0 se pode tentar; senão, quantos segundos faltam para liberar."""
    agora = time.time()
    with _trava:
        lista = _recentes((email, ip), agora)
        if len(lista) < MAX_FALHAS:
            return 0
        return int(JANELA - (agora - lista[0])) + 1


def registrar_falha(email: str, ip: str) -> None:
    agora = time.time()
    with _trava:
        _recentes((email, ip), agora)
        _falhas.setdefault((email, ip), []).append(agora)


def limpar(email: str, ip: str) -> None:
    """Login certo: zera as falhas deste e-mail neste IP."""
    with _trava:
        _falhas.pop((email, ip), None)


def limpar_tudo() -> None:
    """Usado pelos testes, para um teste não interferir no outro."""
    with _trava:
        _falhas.clear()
