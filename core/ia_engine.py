"""
C.A.I.O. — Módulo IA
Motor de inteligência artificial híbrido:
- Modo FAST: Ollama local (qwen3:8b) para tarefas de volume
- Modo DEEP: API externa para relatórios executivos (a implementar)
"""

import ollama
from dotenv import load_dotenv
import os
import json

load_dotenv()

OLLAMA_MODEL_FAST = os.getenv('OLLAMA_MODEL_FAST', 'qwen3:8b')
OLLAMA_MODEL_DEEP = os.getenv('OLLAMA_MODEL_DEEP', 'qwen3:14b')
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://localhost:11434')

_cliente = None


def get_cliente():
    """Retorna o cliente Ollama (singleton)."""
    global _cliente
    if _cliente is None:
        _cliente = ollama.Client(host=OLLAMA_HOST)
    return _cliente


def consultar_ia(prompt: str, modo: str = 'fast', formato_json: bool = False) -> dict:
    """
    Envia prompt para a IA e retorna a resposta.

    Args:
        prompt: O texto do prompt
        modo: 'fast' (local, volume) ou 'deep' (API externa, qualidade)
        formato_json: Se True, pede resposta em JSON

    Returns:
        dict com: sucesso, resposta, modelo, modo
    """
    if modo == 'fast':
        return _consultar_local(prompt, formato_json)
    elif modo == 'deep':
        return _consultar_api_externa(prompt, formato_json)
    else:
        return {"sucesso": False, "erro": f"Modo '{modo}' não reconhecido. Use 'fast' ou 'deep'."}


def _consultar_local(prompt: str, formato_json: bool = False) -> dict:
    """Consulta o Ollama local (modo fast)."""
    try:
        # /no_think para respostas mais rápidas sem cadeia de raciocínio
        prefixo = "/no_think " if not formato_json else "/no_think Responda APENAS com JSON válido. "
        
        resposta = get_cliente().chat(
            model=OLLAMA_MODEL_FAST,
            messages=[{
                'role': 'user',
                'content': prefixo + prompt
            }]
        )

        texto = resposta["message"]["content"]

        # Se pediu JSON, tentar parsear
        resultado_json = None
        if formato_json:
            try:
                # Limpar possíveis markdown code blocks
                texto_limpo = texto.strip()
                if texto_limpo.startswith("```"):
                    texto_limpo = texto_limpo.split("\n", 1)[1]
                    texto_limpo = texto_limpo.rsplit("```", 1)[0]
                resultado_json = json.loads(texto_limpo.strip())
            except json.JSONDecodeError:
                pass  # Retorna texto mesmo assim

        return {
            "sucesso": True,
            "resposta": resultado_json if resultado_json else texto,
            "resposta_texto": texto,
            "modelo": OLLAMA_MODEL_FAST,
            "modo": "fast"
        }

    except Exception as e:
        return {
            "sucesso": False,
            "resposta": None,
            "erro": str(e),
            "modelo": OLLAMA_MODEL_FAST,
            "modo": "fast"
        }


def _consultar_api_externa(prompt: str, formato_json: bool = False) -> dict:
    """
    Consulta API externa para análises profundas (modo deep).
    TODO: Implementar quando definir qual API usar (Claude, GPT, DeepSeek).
    """
    return {
        "sucesso": False,
        "resposta": None,
        "erro": "Modo DEEP ainda não implementado. Configure a API externa.",
        "modelo": None,
        "modo": "deep"
    }


def verificar_conexao() -> bool:
    """Testa se o Ollama está acessível e o modelo está disponível."""
    try:
        resposta = get_cliente().chat(
            model=OLLAMA_MODEL_FAST,
            messages=[{
                'role': 'user',
                'content': '/no_think Responda apenas com: OK'
            }]
        )
        return "OK" in resposta["message"]["content"]
    except Exception:
        return False


# ============================================================
# TESTE DIRETO
# ============================================================

if __name__ == "__main__":
    print("🔵 Testando conexão com o Ollama...")

    if verificar_conexao():
        print("✅ Ollama conectado!")

        # Teste modo fast
        print("\n--- Teste modo FAST (local) ---")
        resultado = consultar_ia("Responda apenas com: IA do C.A.I.O. operacional!")
        if resultado["sucesso"]:
            print(f"    Modelo: {resultado['modelo']}")
            print(f"    Resposta: {resultado['resposta']}")
        else:
            print(f"    ❌ Erro: {resultado['erro']}")

        # Teste modo deep (vai retornar não implementado)
        print("\n--- Teste modo DEEP (API externa) ---")
        resultado = consultar_ia("Teste", modo='deep')
        print(f"    Status: {resultado['erro']}")

    else:
        print("❌ Ollama não está acessível. Verifique se o serviço está rodando.")
