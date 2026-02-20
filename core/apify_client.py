"""
C.A.I.O. — Módulo Apify
Extração de dados públicos do Instagram via Apify API (Trilha B).
Inclui timeout, retry e gravação automática no Supabase.
"""

import requests
import time
from dotenv import load_dotenv
import os

load_dotenv()

APIFY_TOKEN = os.getenv('APIFY_TOKEN')

# Configurações de segurança
TIMEOUT_SEGUNDOS = 300      # 5 minutos máximo de espera
POLLING_INTERVALO = 5       # Verificar status a cada 5 segundos
MAX_RETRIES = 2             # Tentativas em caso de falha de rede


def extrair_posts(username: str, quantidade: int = 10) -> dict:
    """
    Extrai posts públicos de um perfil do Instagram via Apify.
    Retorna dict com: sucesso, posts, custo_usd, run_id, username, duracao_seg
    """
    # Limpar username (remover @ e espaços)
    username = username.strip().lstrip('@').strip()

    if not username:
        print("    ❌ Username vazio.")
        return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": "Username vazio"}

    if not APIFY_TOKEN:
        print("    ❌ APIFY_TOKEN não configurado no .env")
        return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": "Token não configurado"}

    print(f"🔵 Iniciando extração do perfil: @{username}")
    print(f"    Quantidade de posts: {quantidade}")

    url = f"https://api.apify.com/v2/acts/apify~instagram-post-scraper/runs?token={APIFY_TOKEN}"

    payload = {
        "username": [username],
        "resultsLimit": quantidade,
        "resultsType": "posts",
        "addParentData": False
    }

    headers = {"Content-Type": "application/json"}

    # --- Iniciar extração (com retry) ---
    print("    🚀 Enviando requisição ao Apify...")
    inicio = time.time()

    resposta = None
    for tentativa in range(MAX_RETRIES + 1):
        try:
            resposta = requests.post(url, json=payload, headers=headers, timeout=30)
            break
        except requests.exceptions.RequestException as e:
            if tentativa < MAX_RETRIES:
                print(f"    ⚠️ Falha de rede (tentativa {tentativa + 1}/{MAX_RETRIES + 1}): {e}")
                time.sleep(3)
            else:
                print(f"    ❌ Falha de rede após {MAX_RETRIES + 1} tentativas: {e}")
                return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": str(e)}

    if resposta.status_code != 201:
        print(f"    ❌ Erro ao iniciar extração: {resposta.status_code}")
        print(f"    Detalhes: {resposta.text}")
        return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": resposta.text}

    run_id = resposta.json()["data"]["id"]
    print(f"    ✅ Extração iniciada! ID da operação: {run_id}")

    # --- Aguardar conclusão (com timeout) ---
    print("    ⏳ Aguardando conclusão da extração...")
    status_url = f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}"

    while True:
        tempo_decorrido = time.time() - inicio
        if tempo_decorrido > TIMEOUT_SEGUNDOS:
            print(f"    ❌ Timeout: extração demorou mais de {TIMEOUT_SEGUNDOS}s. Abortando.")
            return {"sucesso": False, "posts": [], "custo_usd": 0,
                    "run_id": run_id, "erro": "Timeout"}

        try:
            status_resp = requests.get(status_url, timeout=10)
            status = status_resp.json()["data"]["status"]
            print(f"    Status atual: {status} ({int(tempo_decorrido)}s)")
        except requests.exceptions.RequestException as e:
            print(f"    ⚠️ Erro ao verificar status: {e}")
            time.sleep(POLLING_INTERVALO)
            continue

        if status == "SUCCEEDED":
            break
        elif status in ["FAILED", "ABORTED", "TIMED-OUT"]:
            print(f"    ❌ Extração falhou com status: {status}")
            return {"sucesso": False, "posts": [], "custo_usd": 0,
                    "run_id": run_id, "erro": f"Status: {status}"}

        time.sleep(POLLING_INTERVALO)

    duracao = int(time.time() - inicio)

    # --- Buscar resultados ---
    print("    🔍 Buscando resultados...")
    try:
        dataset_id = status_resp.json()["data"]["defaultDatasetId"]
        resultado_url = f"https://api.apify.com/v2/datasets/{dataset_id}/items?token={APIFY_TOKEN}"
        posts = requests.get(resultado_url, timeout=30).json()
    except Exception as e:
        print(f"    ❌ Erro ao buscar resultados: {e}")
        return {"sucesso": False, "posts": [], "custo_usd": 0,
                "run_id": run_id, "erro": str(e)}

    custo_usd = status_resp.json()["data"].get("usageTotalUsd", 0)
    print(f"    💰 Custo real da operação: USD {custo_usd:.4f}")
    print(f"    📊 Posts coletados: {len(posts)}")
    print(f"    ⏱️ Duração: {duracao}s")

    return {
        "sucesso": True,
        "posts": posts,
        "custo_usd": custo_usd,
        "run_id": run_id,
        "username": username,
        "duracao_seg": duracao
    }


def extrair_e_salvar(username: str, quantidade: int = 10) -> dict:
    """
    Extrai posts E salva no Supabase automaticamente.
    Cria o perfil se não existir. Registra custo financeiro.
    Retorna o resultado completo da operação.
    """
    # Importar aqui para evitar import circular
    from core.supabase_client import (
        buscar_perfil, criar_perfil, atualizar_perfil,
        salvar_postagens, registrar_custo_apify
    )

    # 1. Extrair via Apify
    resultado = extrair_posts(username, quantidade)

    if not resultado["sucesso"]:
        return resultado

    # 2. Garantir que o perfil existe no banco
    perfil = buscar_perfil(username)
    if not perfil:
        print(f"    📝 Criando perfil para @{username}...")
        perfil = criar_perfil(username)

    perfil_id = perfil['id']

    # 3. Salvar posts no banco
    print("    💾 Salvando posts no Supabase...")
    posts_salvos = salvar_postagens(
        perfil_id=perfil_id,
        posts=resultado["posts"],
        custo_usd=resultado["custo_usd"],
        username=username
    )
    print(f"    ✅ {posts_salvos} posts salvos no banco.")

    # 4. Registrar custo financeiro
    registrar_custo_apify(
        perfil_id=perfil_id,
        username=username,
        run_id=resultado["run_id"],
        custo_usd=resultado["custo_usd"],
        posts_coletados=len(resultado["posts"]),
        duracao_seg=resultado.get("duracao_seg")
    )
    print("    ✅ Custo registrado no financeiro.")

    # 5. Atualizar custo acumulado no perfil
    custo_atual = perfil.get('custo_acumulado', 0) or 0
    atualizar_perfil(perfil_id, {
        "custo_acumulado": custo_atual + resultado["custo_usd"]
    })

    resultado["perfil_id"] = perfil_id
    resultado["posts_salvos"] = posts_salvos

    return resultado


# ============================================================
# TESTE DIRETO
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("TESTE 1: Extração simples (sem salvar no banco)")
    print("=" * 50)
    resultado = extrair_posts("instagram", quantidade=3)

    if resultado["sucesso"]:
        print("\n✅ Extração concluída com sucesso!")
        print(f"    Total de posts: {len(resultado['posts'])}")
        print(f"    Custo: USD {resultado['custo_usd']:.4f}")
        if resultado['posts']:
            print("\n📋 Primeiro post coletado:")
            post = resultado['posts'][0]
            print(f"    Likes: {post.get('likesCount', 'N/A')}")
            print(f"    Comentários: {post.get('commentsCount', 'N/A')}")
            print(f"    Tipo: {post.get('type', 'N/A')}")
            print(f"    URL: {post.get('url', 'N/A')}")
    else:
        print(f"\n❌ Extração falhou: {resultado.get('erro', 'desconhecido')}")
