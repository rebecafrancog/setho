"""Regras de negócio para os dados que as ONGs cadastram.

Cada função recebe o valor que veio do navegador e devolve o valor já
convertido, ou levanta DadoInvalido com uma mensagem para a pessoa.
As rotas transformam DadoInvalido em resposta 400 (pedido inválido).

Por que aqui e não só no formulário: qualquer pessoa pode chamar a API
direto, sem passar pela tela. Quem garante as regras é o backend.
"""

import re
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


# ---------- Chave Pix da ONG (doações vão direto para a conta dela) ----------

def _cpf_valido(numeros: str) -> bool:
    if len(numeros) != 11 or numeros == numeros[0] * 11:
        return False
    for tamanho in (9, 10):
        soma = sum(int(numeros[i]) * (tamanho + 1 - i) for i in range(tamanho))
        if (soma * 10 % 11) % 10 != int(numeros[tamanho]):
            return False
    return True


def _cnpj_valido(numeros: str) -> bool:
    if len(numeros) != 14 or numeros == numeros[0] * 14:
        return False
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for tamanho, pesos_usados in ((12, pesos), (13, [6] + pesos)):
        resto = sum(int(numeros[i]) * pesos_usados[i] for i in range(tamanho)) % 11
        if (0 if resto < 2 else 11 - resto) != int(numeros[tamanho]):
            return False
    return True


_EVP = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def chave_pix(valor) -> str | None:
    """Chave Pix nos formatos do Banco Central, já padronizada.

    - e-mail: em minúsculas;
    - chave aleatória: o código de 36 caracteres, em minúsculas;
    - celular: +55 + DDD + número ("+5583999990000"). Precisa começar com +55
      ou ter parênteses no DDD, para não ser confundido com um CPF;
    - CPF (11 números) e CNPJ (14 números): só os números, com os dígitos
      verificadores conferidos.
    Vazio = a ONG não recebe por Pix (a tela mostra o Pix de demonstração).
    """
    texto = str(valor or "").strip()
    if not texto:
        return None
    if "@" in texto:
        email = texto.lower()
        if len(email) > 77 or not _EMAIL.match(email):
            raise DadoInvalido("A chave Pix de e-mail parece incompleta. Confira o endereço.")
        return email
    if _EVP.match(texto.lower()):
        return texto.lower()
    numeros = _so_digitos(texto)
    if texto.startswith("+") or "(" in texto:
        if numeros.startswith("55"):
            numeros = numeros[2:]
        if len(numeros) not in (10, 11) or numeros[0] == "0" or numeros[:2] < "11":
            raise DadoInvalido("A chave Pix de celular precisa ter DDD, por exemplo +55 83 99999-0000.")
        return "+55" + numeros
    if len(numeros) == 11 and not any(c.isalpha() for c in texto):
        if not _cpf_valido(numeros):
            raise DadoInvalido(
                "Esse CPF não é válido. Se a chave for um celular, escreva com +55, "
                "por exemplo +55 83 99999-0000."
            )
        return numeros
    if len(numeros) == 14 and not any(c.isalpha() for c in texto):
        if not _cnpj_valido(numeros):
            raise DadoInvalido("Esse CNPJ não é válido. Confira os números da chave Pix.")
        return numeros
    raise DadoInvalido(
        "Chave Pix não reconhecida. Use CPF, CNPJ, e-mail, celular com +55 ou a chave aleatória."
    )


# ---------- Documentos: CPF (voluntário) e CNPJ (ONG) ----------

def cpf(valor) -> str:
    """CPF com dígitos verificadores corretos. Guardado só com os números."""
    numeros = _so_digitos(valor)
    if not _cpf_valido(numeros):
        raise DadoInvalido("CPF inválido. Confira os 11 números.")
    return numeros


def cnpj(valor) -> str:
    """CNPJ com dígitos verificadores corretos. Guardado só com os números."""
    numeros = _so_digitos(valor)
    if not _cnpj_valido(numeros):
        raise DadoInvalido("CNPJ inválido. Confira os 14 números.")
    return numeros


def so_numeros(valor) -> str:
    """Só os números de um texto (ex.: para comparar um CNPJ já gravado)."""
    return _so_digitos(valor)


# ---------- Vagas de voluntariado ----------

STATUS_VAGA = ("Ativo", "Encerrado")


def data_de_termino(valor, inicio: str, atual: str | None = None) -> str:
    """Data de término estimada da vaga (RN03): futura e não antes do início."""
    termino = data_futura(valor, "A data de término", atual)
    if termino < inicio:  # AAAA-MM-DD: comparar o texto é comparar as datas
        raise DadoInvalido("A data de término não pode ser antes da data de início.")
    return termino


def status_vaga(valor) -> str:
    """Só a ONG muda o status (RN02): "Ativo" (aberta) ou "Encerrado"."""
    if valor not in STATUS_VAGA:
        raise DadoInvalido("Status inválido: use Ativo ou Encerrado.")
    return valor



# ---------- Contas: nome da pessoa e senha forte ----------

NOME_MAXIMO = 120
SENHA_MINIMA = 8
SENHA_MAXIMA = 128
_PONTUACAO_DO_NOME = " '-.’"


def nome_pessoa(valor) -> str:
    """Nome de pessoa (voluntário ou responsável pela ONG): só letras.

    Aceita acentos, espaços, hífen, apóstrofo e ponto ("Maria D'Ávila",
    "Ana-Luísa", "J. Silva"). Números e outros símbolos são recusados.
    Espaços repetidos viram um só.
    """
    nome = " ".join(str(valor or "").split())
    if not nome:
        raise DadoInvalido("Preencha o nome.")
    if len(nome) > NOME_MAXIMO:
        raise DadoInvalido(f"O nome pode ter no máximo {NOME_MAXIMO} caracteres.")
    if any(c.isdigit() for c in nome):
        raise DadoInvalido("O nome não pode ter números.")
    if not all(c.isalpha() or c in _PONTUACAO_DO_NOME for c in nome):
        raise DadoInvalido("O nome deve ter apenas letras, sem números ou símbolos.")
    if sum(c.isalpha() for c in nome) < 2:
        raise DadoInvalido("Informe um nome com pelo menos 2 letras.")
    return nome


def senha_forte(valor) -> str:
    """Senha nova: pelo menos 8 caracteres, com letra, número e caractere especial.

    Vale para criar conta, trocar e recuperar a senha. O login de contas
    antigas não muda: quem já tem senha continua entrando com ela.
    """
    senha = str(valor or "")
    faltando = []
    if len(senha) < SENHA_MINIMA:
        faltando.append(f"pelo menos {SENHA_MINIMA} caracteres")
    if not any(c.isalpha() for c in senha):
        faltando.append("uma letra")
    if not any(c.isdigit() for c in senha):
        faltando.append("um número")
    if not any(not c.isalnum() and not c.isspace() for c in senha):
        faltando.append("um caractere especial (como ! @ # $ %)")
    if faltando:
        raise DadoInvalido("A senha precisa ter " + ", ".join(faltando) + ".")
    if len(senha) > SENHA_MAXIMA:
        raise DadoInvalido(f"A senha pode ter no máximo {SENHA_MAXIMA} caracteres.")
    return senha
