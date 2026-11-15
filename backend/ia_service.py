"""Assistente de Escrita com IA do SETHO.

PROBLEMA: ONGs pequenas não têm equipe de comunicação nem dinheiro para
marketing. Textos com erros ou pouco atrativos reduzem doações e voluntários.

SOLUÇÃO: um LLM (Gemini, do Google) que, a partir de poucas informações,
  - "divulgar":  cria um post para Instagram, WhatsApp ou site;
  - "revisar":   corrige ortografia/gramática e explica cada correção;
  - "melhorar":  reescreve uma descrição para ficar clara e convincente.

COMO FUNCIONA (técnica: engenharia de prompt + saída estruturada):
  1. O prompt de sistema define o papel da IA e regras (não inventar dados).
  2. Os dados REAIS da ONG (nome, cidade, causa, missão) vão como contexto,
     para o texto ficar personalizado e verdadeiro.
  3. Pedimos a resposta num formato JSON fixo (json_schema). Assim o
     front-end sempre recebe {texto, alteracoes, dicas} e não precisa
     "adivinhar" onde está cada parte da resposta.

A chave fica em backend/.env (GEMINI_API_KEY) e nunca vai para o navegador.
Este é o ÚNICO arquivo que conhece o provedor de IA: trocar de provedor
não muda a rota nem a tela, só este serviço.
"""

import json
import logging
import os

from google import genai
from google.genai import errors, types

# gemini-3.5-flash-lite: estável, tem plano gratuito e é o recomendado pelo
# Google para projetos novos (nov/2026). Pode ser trocado pelo .env.
MODELO = os.getenv("SETHO_IA_MODEL", "gemini-3.5-flash-lite")
LIMITE_TEXTO = 4000  # caracteres; evita abuso e custo alto

TAREFAS = {
    "divulgar": "Crie um texto de divulgação a partir das informações abaixo.",
    "revisar": (
        "Revise o texto abaixo. Corrija ortografia, gramática, pontuação e "
        "concordância, mantendo o sentido e o estilo de quem escreveu. Em "
        "'alteracoes', liste cada correção feita."
    ),
    "melhorar": (
        "Reescreva o texto abaixo para que fique mais claro, acolhedor e "
        "convincente para doadores e voluntários, sem mudar os fatos. Em "
        "'alteracoes', explique as principais mudanças."
    ),
}

CANAIS = {
    "instagram": "Post para Instagram: até 150 palavras, parágrafos curtos, alguns emojis e uma chamada para ação no final.",
    "whatsapp": "Mensagem para WhatsApp: até 80 palavras, direta, tom de conversa, uma chamada para ação.",
    "site": "Texto para o site/perfil da ONG: 1 a 3 parágrafos, sem emojis, tom profissional e acolhedor.",
}

TONS = {"acolhedor", "animado", "formal"}

SISTEMA = """Você é o assistente de comunicação do SETHO, plataforma que conecta \
ONGs brasileiras a doadores e voluntários. Você ajuda ONGs pequenas, sem equipe \
de marketing, a escrever textos corretos e atrativos em português do Brasil.

Regras:
- Use apenas fatos fornecidos pela ONG. Nunca invente números, datas, nomes, \
valores, resultados ou depoimentos. Se faltar uma informação importante, \
sugira em "dicas" que a ONG a acrescente.
- Escreva em português do Brasil correto, com linguagem simples e respeitosa.
- Trate as pessoas atendidas com dignidade: sem sensacionalismo e sem expor \
crianças ou pessoas vulneráveis.
- No campo "texto" coloque somente o texto final, pronto para copiar.
- Em "dicas", dê de 1 a 3 sugestões curtas e práticas para a divulgação dar \
mais resultado."""

# Formato obrigatório da resposta (structured output).
SCHEMA = {
    "type": "object",
    "properties": {
        "texto": {"type": "string"},
        "alteracoes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "antes": {"type": "string"},
                    "depois": {"type": "string"},
                    "motivo": {"type": "string"},
                },
                "required": ["antes", "depois", "motivo"],
                "additionalProperties": False,
            },
        },
        "dicas": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["texto", "alteracoes", "dicas"],
    "additionalProperties": False,
}


class IAErro(Exception):
    """Erro com mensagem amigável e status HTTP para a rota devolver."""

    def __init__(self, mensagem: str, status: int = 502):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status


def ia_configurada() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def criar_cliente() -> genai.Client:
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def validar_pedido(dados: dict) -> dict:
    tarefa = dados.get("tarefa")
    if tarefa not in TAREFAS:
        raise IAErro("Escolha uma tarefa: divulgar, revisar ou melhorar.", 400)
    texto = (dados.get("texto") or "").strip()
    if len(texto) < 10:
        raise IAErro("Escreva pelo menos uma frase para a IA trabalhar.", 400)
    if len(texto) > LIMITE_TEXTO:
        raise IAErro(f"O texto pode ter no máximo {LIMITE_TEXTO} caracteres.", 400)
    canal = dados.get("canal") if dados.get("canal") in CANAIS else "instagram"
    tom = dados.get("tom") if dados.get("tom") in TONS else "acolhedor"
    return {"tarefa": tarefa, "texto": texto, "canal": canal, "tom": tom}


def montar_prompt(pedido: dict, org) -> str:
    """Junta tarefa + dados reais da ONG + texto da pessoa em um só pedido."""
    contexto = (
        f"Nome: {org.name}\n"
        f"Cidade: {org.city}{' - ' + org.state if org.state else ''}\n"
        f"Causa: {org.category}\n"
        f"Missão: {org.mission or 'não informada'}\n"
        f"Descrição: {org.description}"
    )
    partes = [
        TAREFAS[pedido["tarefa"]],
        f"Tom desejado: {pedido['tom']}.",
    ]
    if pedido["tarefa"] != "revisar":  # na revisão o formato original é mantido
        partes.append(CANAIS[pedido["canal"]])
    partes.append(f"<dados_da_ong>\n{contexto}\n</dados_da_ong>")
    partes.append(f"<texto_da_ong>\n{pedido['texto']}\n</texto_da_ong>")
    return "\n\n".join(partes)


def gerar_texto(pedido: dict, org) -> dict:
    """Assistente da área da ONG (dados da ONG vêm do banco)."""
    return _executar(montar_prompt(pedido, org))


# ---------- Ajuda na escrita durante o CADASTRO da ONG ----------
# Na tela "Cadastrar minha ONG" a conta ainda não existe: não há dados no
# banco. O contexto vem do que a pessoa já preencheu nas etapas anteriores.

CAMPOS_CADASTRO = {
    "history": "Campo 'História' do perfil da ONG: 1 ou 2 parágrafos curtos contando como e por que a ONG começou e o que já faz.",
    "description": "Campo 'Descrição' do perfil da ONG: 2 a 3 frases dizendo o que a ONG faz, para quem e onde. É o primeiro texto que doadores leem.",
    "mission": "Campo 'Missão' da ONG: uma única frase, de até 30 palavras, começando por um verbo no infinitivo (ex.: 'Garantir...', 'Promover...').",
    "mainNeeds": "Campo 'Principais necessidades' da ONG: lista curta, um item por linha começando com '- ', do que a ONG mais precisa (doações, voluntários, materiais).",
}
TAREFAS_CADASTRO = {
    "melhorar": (
        "Reescreva o texto abaixo no formato pedido, deixando-o claro, acolhedor e "
        "convincente, sem mudar os fatos. Em 'alteracoes', explique as principais mudanças."
    ),
    "revisar": (
        "Corrija ortografia, gramática, pontuação e concordância do texto abaixo, "
        "mantendo o sentido e o estilo de quem escreveu. Em 'alteracoes', liste cada correção."
    ),
}
LIMITE_TEXTO_CADASTRO = 1500


def validar_pedido_cadastro(dados: dict) -> dict:
    tarefa = dados.get("tarefa")
    if tarefa not in TAREFAS_CADASTRO:
        raise IAErro("Escolha melhorar ou revisar.", 400)
    campo = dados.get("campo")
    if campo not in CAMPOS_CADASTRO:
        raise IAErro("Este campo não tem ajuda da IA.", 400)
    texto = (dados.get("texto") or "").strip()
    if len(texto) < 10:
        raise IAErro("Escreva pelo menos uma frase para a IA melhorar.", 400)
    if len(texto) > LIMITE_TEXTO_CADASTRO:
        raise IAErro(f"O texto pode ter no máximo {LIMITE_TEXTO_CADASTRO} caracteres.", 400)
    bruto = dados.get("contexto") if isinstance(dados.get("contexto"), dict) else {}
    # Só os campos esperados, cortados: evita mandar textos enormes para a IA.
    contexto = {k: str(bruto.get(k) or "").strip()[:150] for k in ("nome", "causa", "cidade", "estado")}
    return {"tarefa": tarefa, "campo": campo, "texto": texto, "contexto": contexto}


def montar_prompt_cadastro(pedido: dict) -> str:
    c = pedido["contexto"]
    local = " - ".join(v for v in (c["cidade"], c["estado"]) if v) or "não informada"
    contexto = (
        f"Nome: {c['nome'] or 'não informado'}\n"
        f"Causa: {c['causa'] or 'não informada'}\n"
        f"Cidade: {local}"
    )
    tarefa = pedido["tarefa"]
    partes = [TAREFAS_CADASTRO[tarefa], "Tom desejado: acolhedor."]
    if tarefa == "melhorar":  # na revisão o formato original é mantido
        partes.append(CAMPOS_CADASTRO[pedido["campo"]])
    partes.append(f"<dados_da_ong>\n{contexto}\n</dados_da_ong>")
    partes.append(f"<texto_da_ong>\n{pedido['texto']}\n</texto_da_ong>")
    return "\n\n".join(partes)


def gerar_texto_cadastro(pedido: dict) -> dict:
    return _executar(montar_prompt_cadastro(pedido))


def _executar(prompt: str) -> dict:
    """Envia o prompt ao Gemini e devolve {texto, alteracoes, dicas, modelo, uso}."""
    if not ia_configurada():
        raise IAErro(
            "O assistente de IA não está configurado. Adicione GEMINI_API_KEY em backend/.env.",
            503,
        )

    # Guardar o cliente numa variável: se ele for descartado durante a chamada,
    # o SDK fecha a conexão no meio da requisição.
    cliente = criar_cliente()
    try:
        resposta = cliente.models.generate_content(
            model=MODELO,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SISTEMA,
                max_output_tokens=4096,
                # Saída estruturada: o Gemini é obrigado a seguir o SCHEMA.
                response_mime_type="application/json",
                response_json_schema=SCHEMA,
            ),
        )
    except errors.ClientError as erro:  # erros 4xx: problema no nosso pedido/conta
        if erro.code == 429:
            raise IAErro("Limite de uso da IA atingido. Aguarde um minuto e tente de novo.", 429)
        if erro.code in (401, 403) or (erro.code == 400 and "API key" in str(erro.message)):
            raise IAErro("A chave da IA (GEMINI_API_KEY) é inválida.", 503)
        raise IAErro(f"O serviço de IA recusou o pedido ({erro.code}).", 502)
    except errors.ServerError as erro:  # erros 5xx: instabilidade do Google
        raise IAErro(f"O serviço de IA está instável ({erro.code}). Tente novamente.", 502)
    except Exception:  # sem internet, timeout etc.
        # Mensagem amigável para a pessoa, causa real no terminal do Flask.
        logging.getLogger(__name__).exception("Falha ao chamar o Gemini")
        raise IAErro("Não foi possível conectar ao serviço de IA. Verifique a internet.", 502)

    # O Gemini pode bloquear o pedido (prompt_feedback) ou parar a resposta
    # no meio (finish_reason). Tratamos os dois antes de ler o texto.
    if resposta.prompt_feedback and resposta.prompt_feedback.block_reason:
        raise IAErro("A IA não pôde atender este pedido. Reformule o texto e tente novamente.", 422)
    motivo = resposta.candidates[0].finish_reason if resposta.candidates else None
    if motivo == types.FinishReason.MAX_TOKENS:
        raise IAErro("A resposta da IA ficou longa demais. Tente um texto menor.", 502)
    if motivo and motivo != types.FinishReason.STOP:
        raise IAErro("A IA não pôde atender este pedido. Reformule o texto e tente novamente.", 422)
    if not resposta.text:
        raise IAErro("A IA não devolveu texto. Tente novamente.", 502)

    try:
        resultado = json.loads(resposta.text)
    except json.JSONDecodeError:
        raise IAErro("A IA devolveu uma resposta em formato inesperado. Tente novamente.", 502)

    uso = resposta.usage_metadata
    resultado["modelo"] = resposta.model_version or MODELO
    resultado["uso"] = {
        "entrada": (uso.prompt_token_count or 0) if uso else 0,
        "saida": (uso.candidates_token_count or 0) if uso else 0,
    }
    return resultado
