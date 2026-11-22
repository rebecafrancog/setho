"""CPFs e CNPJs válidos para os testes (gerados, não pertencem a ninguém).

Cada chamada devolve um número diferente, porque o SETHO não aceita dois
cadastros com o mesmo documento.
"""

from itertools import count

_contador = count(100)


def _dv_cpf(base: str) -> str:
    for tamanho in (9, 10):
        soma = sum(int(base[i]) * (tamanho + 1 - i) for i in range(tamanho))
        base += str((soma * 10 % 11) % 10)
    return base


def _dv_cnpj(base: str) -> str:
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for pesos_usados in (pesos, [6] + pesos):
        resto = sum(int(base[i]) * pesos_usados[i] for i in range(len(base))) % 11
        base += str(0 if resto < 2 else 11 - resto)
    return base


def novo_cpf() -> str:
    """CPF válido e ainda não usado nesta rodada de testes, ex.: "200000100XX"."""
    return _dv_cpf(f"2{next(_contador):08d}")


def novo_cnpj() -> str:
    """CNPJ válido e ainda não usado nesta rodada de testes."""
    return _dv_cnpj(f"5{next(_contador):07d}0001")


def com_mascara_cpf(numeros: str) -> str:
    return f"{numeros[:3]}.{numeros[3:6]}.{numeros[6:9]}-{numeros[9:]}"


def com_mascara_cnpj(numeros: str) -> str:
    return f"{numeros[:2]}.{numeros[2:5]}.{numeros[5:8]}/{numeros[8:12]}-{numeros[12:]}"
