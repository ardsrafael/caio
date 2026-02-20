"""
C.A.I.O. — Módulo IA
Motor híbrido: Ollama local (fast) + API externa (deep).
"""

import ollama
from dotenv import load_dotenv
import os
import json
import time

load_dotenv()

OLLAMA_MODEL_FAST = os.getenv('OLLAMA_MODEL_FAST', 'qwen3:8b')
OLLAMA_MODEL_DEEP = os.getenv('OLLAMA_MODEL_DEEP', 'qwen3:14b')
_raw_host = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
OLLAMA_HOST = 'http://localhost:11434' if _raw_host in ['0.0.0.0', '127.0.0.1', ''] else _raw_host

_cliente = None


def get_cliente():
    global _cliente
    if _cliente is None:
        _cliente = ollama.Client(host=OLLAMA_HOST)
    return _cliente


def consultar_ia(prompt: str, modo: str = 'fast', formato_json: bool = False) -> dict:
    if modo == 'fast':
        return _consultar_local(prompt, formato_json)
    elif modo == 'deep':
        return _consultar_api_externa(prompt, formato_json)
    else:
        return {"sucesso": False, "erro": "Modo nao reconhecido."}


def _consultar_local(prompt: str, formato_json: bool = False) -> dict:
    try:
        inicio = time.time()

        prefixo = "/no_think "
        if formato_json:
            prefixo = "/no_think Responda APENAS com JSON valido, sem texto adicional. "

        resposta = get_cliente().chat(
            model=OLLAMA_MODEL_FAST,
            messages=[{'role': 'user', 'content': prefixo + prompt}]
        )

        duracao_ms = int((time.time() - inicio) * 1000)
        texto = resposta["message"]["content"]

        resultado_json = None
        if formato_json:
            try:
                texto_limpo = texto.strip()
                if texto_limpo.startswith("```"):
                    texto_limpo = texto_limpo.split("\n", 1)[1]
                    texto_limpo = texto_limpo.rsplit("```", 1)[0]
                resultado_json = json.loads(texto_limpo.strip())
            except json.JSONDecodeError:
                try:
                    inicio_json = texto.index("{")
                    fim_json = texto.rindex("}") + 1
                    resultado_json = json.loads(texto[inicio_json:fim_json])
                except (ValueError, json.JSONDecodeError):
                    pass

        return {
            "sucesso": True,
            "resposta": resultado_json if resultado_json else texto,
            "resposta_texto": texto,
            "modelo": OLLAMA_MODEL_FAST,
            "modo": "fast",
            "duracao_ms": duracao_ms
        }

    except Exception as e:
        return {
            "sucesso": False,
            "resposta": None,
            "erro": str(e),
            "modelo": OLLAMA_MODEL_FAST,
            "modo": "fast",
            "duracao_ms": 0
        }


def _consultar_api_externa(prompt: str, formato_json: bool = False) -> dict:
    return {
        "sucesso": False,
        "resposta": None,
        "erro": "Modo DEEP ainda nao implementado.",
        "modelo": None,
        "modo": "deep",
        "duracao_ms": 0
    }


def verificar_conexao() -> bool:
    try:
        resposta = get_cliente().chat(
            model=OLLAMA_MODEL_FAST,
            messages=[{'role': 'user', 'content': '/no_think Responda apenas: OK'}]
        )
        return "OK" in resposta["message"]["content"]
    except Exception:
        return False


# ============================================================
# D1: TAGUEAMENTO AUTOMATICO
# ============================================================

def taguear_post(legenda: str, tipo: str, likes: int, comentarios: int) -> dict:
    prompt = """Analise esta publicacao do Instagram e classifique:

DADOS:
- Tipo: """ + str(tipo) + """
- Legenda: """ + str(legenda[:500] if legenda else 'Sem legenda') + """
- Likes: """ + str(likes) + """
- Comentarios: """ + str(comentarios) + """

FORMATO (escolha UM):
reels_edicao_dinamica, reels_talking_head, carrossel_educativo, imagem_estatica, stories_repost, meme_humor, bastidores, outro

ESTILO (escolha UM):
tecnico, motivacional, educativo, entretenimento, institucional, pessoal, vendas, outro

Responda APENAS com JSON:
{"formato": "...", "estilo": "...", "confianca": 0.85}"""

    return consultar_ia(prompt, modo='fast', formato_json=True)


# ============================================================
# D2: LEITURA SEMANTICA DE COMENTARIOS
# ============================================================

def analisar_sentimento_comentarios(comentarios_texto: str, legenda: str = "") -> dict:
    prompt = """Analise os comentarios abaixo de uma publicacao do Instagram.

LEGENDA DO POST: """ + str(legenda[:300] if legenda else 'Sem legenda') + """

COMENTARIOS:
""" + str(comentarios_texto[:2000]) + """

Separe os comentarios em: duvidas, elogios (prova social) e criticas.
Identifique o assunto principal.

Responda APENAS com JSON:
{
    "duvidas": {"quantidade": 0, "exemplos": ["ex1", "ex2"]},
    "elogios": {"quantidade": 0, "exemplos": ["ex1", "ex2"]},
    "criticas": {"quantidade": 0, "exemplos": ["ex1", "ex2"]},
    "assunto_principal": "descricao do tema central",
    "sentimento_geral": "positivo/negativo/neutro/misto"
}"""

    return consultar_ia(prompt, modo='fast', formato_json=True)


# ============================================================
# D3: RADAR DE LACUNAS (CONTENT GAP)
# ============================================================

def detectar_content_gaps(legenda: str, duvidas: list, assunto: str) -> dict:
    duvidas_texto = "\n".join(["- " + d for d in duvidas[:10]]) if duvidas else "Nenhuma duvida identificada"

    prompt = """Analise a lacuna entre o que foi publicado e o que o publico perguntou.

CONTEUDO PUBLICADO (legenda):
""" + str(legenda[:500] if legenda else 'Sem legenda') + """

ASSUNTO IDENTIFICADO: """ + str(assunto) + """

DUVIDAS DO PUBLICO:
""" + duvidas_texto + """

Identifique temas abordados, perguntas nao respondidas, e sugira novos conteudos.

Responda APENAS com JSON:
{
    "temas_abordados": ["tema1", "tema2"],
    "lacunas": ["lacuna1", "lacuna2"],
    "sugestoes_conteudo": [
        {"titulo": "Ideia de post", "formato_sugerido": "carrossel/reels/imagem", "justificativa": "por que criar"}
    ],
    "score_lacuna": 0.7
}"""

    return consultar_ia(prompt, modo='fast', formato_json=True)


# ============================================================
# D4: CO-PILOTO TRADUTOR
# ============================================================

def traduzir_metricas(metricas: dict) -> dict:
    prompt = """Voce eh um consultor de marketing digital explicando metricas do Instagram para um empresario.

METRICAS:
- Curtidas: """ + str(metricas.get('likes', 0)) + """
- Comentarios: """ + str(metricas.get('comentarios', 0)) + """
- Salvamentos: """ + str(metricas.get('salvamentos', 0)) + """
- Compartilhamentos: """ + str(metricas.get('compartilhamentos', 0)) + """
- Visualizacoes: """ + str(metricas.get('visualizacoes', 0)) + """
- Tipo do post: """ + str(metricas.get('tipo', 'N/A')) + """
- Engajamento total: """ + str(metricas.get('engajamento_total', 0)) + """

Escreva exatamente 2 frases curtas em portugues brasileiro:
- Frase 1: O que esses numeros significam em termos praticos
- Frase 2: Uma recomendacao concreta baseada nos dados

Responda APENAS com JSON:
{"interpretacao": "frase explicativa", "recomendacao": "frase com acao concreta"}"""

    return consultar_ia(prompt, modo='fast', formato_json=True)


if __name__ == "__main__":
    print("Testando conexao com o Ollama...")
    if verificar_conexao():
        print("Ollama conectado!")
        resultado = taguear_post("5 dicas de produtividade", "Video", 5000, 200)
        if resultado["sucesso"]:
            print("Tagueamento:", resultado['resposta'])
        else:
            print("Erro:", resultado['erro'])
    else:
        print("Ollama nao acessivel.")
