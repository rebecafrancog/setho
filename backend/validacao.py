"""Regras de negócio para os dados que as ONGs cadastram.

Cada função recebe o valor que veio do navegador e devolve o valor já
convertido, ou levanta DadoInvalido com uma mensagem para a pessoa.
As rotas transformam DadoInvalido em resposta 400 (pedido inválido).

Por que aqui e não só no formulário: qualquer pessoa pode chamar a API
direto, sem passar pela tela. Quem garante as regras é o backend.
"""

from datetime import date
from decimal import Decimal, InvalidOperation

META_MAXIMA = Decimal("10000000000")  # limite da coluna Numeric(12, 2)
VAGAS_MAXIMAS = 10000


class DadoInvalido(ValueError):
    """Valor recusado; a mensagem é mostrada para quem preencheu."""


def meta(valor) -> Decimal:
    """Meta em reais: número maior que zero, com 2 casas decimais."""
    try:
        numero = Decimal(str(valor)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        raise DadoInvalido("A meta precisa ser um número, por exemplo 1500.")
    if not numero.is_finite() or numero <= 0:
        raise DadoInvalido("A meta precisa ser maior que zero.")
    if numero >= META_MAXIMA:
        raise DadoInvalido("A meta está acima do valor permitido.")
    return numero


def vagas(valor) -> int:
    """Número de vagas de voluntariado: inteiro de 1 a 10.000."""
    try:
        numero = int(str(valor))
    except (TypeError, ValueError):
        raise DadoInvalido("O número de vagas precisa ser um número inteiro.")
    if not 1 <= numero <= VAGAS_MAXIMAS:
        raise DadoInvalido(f"O número de vagas precisa ficar entre 1 e {VAGAS_MAXIMAS}.")
    return numero


def data_futura(valor, campo: str = "A data", atual: str | None = None) -> str:
    """Data no formato AAAA-MM-DD, de hoje em diante.

    `atual` é a data já gravada: numa edição, manter a mesma data (mesmo que
    já tenha passado) é permitido, para a ONG conseguir editar outros campos
    de uma vaga ou campanha antiga.
    """
    texto = str(valor or "").strip()
    try:
        dia = date.fromisoformat(texto)
    except ValueError:
        raise DadoInvalido(f"{campo} precisa estar no formato AAAA-MM-DD.")
    if texto != atual and dia < date.today():
        raise DadoInvalido(f"{campo} não pode estar no passado.")
    return texto


def prazo_opcional(valor, atual: str | None = None) -> str | None:
    """Prazo de necessidade ou projeto: pode ficar em branco."""
    if valor in (None, ""):
        return None
    return data_futura(valor, "O prazo", atual)


# ---------- Endereço e contato (cadastro de usuários e ONGs) ----------

# As 27 unidades federativas do Brasil.
UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}


def _so_digitos(valor) -> str:
    return "".join(c for c in str(valor or "") if c.isdigit())


def uf(valor) -> str:
    """Sigla do estado, ex.: "PB"."""
    sigla = str(valor or "").strip().upper()
    if sigla not in UFS:
        raise DadoInvalido("Escolha um estado da lista.")
    return sigla


def cep(valor) -> str:
    """CEP com 8 números. Guardado sem traço: "58055000"."""
    numeros = _so_digitos(valor)
    if len(numeros) != 8:
        raise DadoInvalido("O CEP precisa ter 8 números, por exemplo 58055-000.")
    return numeros


def whatsapp(valor) -> str:
    """Celular ou fixo com DDD: 10 ou 11 números, sem o +55.

    Guardado só com números ("83999990001"); a tela formata para mostrar
    e monta o link https://wa.me/55<numero>.
    """
    numeros = _so_digitos(valor)
    if numeros.startswith("55") and len(numeros) in (12, 13):
        numeros = numeros[2:]  # aceita quem digitou com o código do país
    if len(numeros) not in (10, 11) or numeros[0] == "0" or numeros[:2] < "11":
        raise DadoInvalido("Informe o WhatsApp com DDD, por exemplo (83) 99999-0000.")
    return numeros
