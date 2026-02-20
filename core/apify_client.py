"""
C.A.I.O. — Módulo Apify
Extração de dados públicos do Instagram via Apify API.
"""

import requests
import time
from dotenv import load_dotenv
import os

load_dotenv()

APIFY_TOKEN = os.getenv('APIFY_TOKEN')
TIMEOUT_SEGUNDOS = 300
POLLING_INTERVALO = 5
MAX_RETRIES = 2


def extrair_posts(username: str, quantidade: int = 10) -> dict:
    username = username.strip().lstrip('@').strip()

    if not username:
        return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": "Username vazio"}
    if not APIFY_TOKEN:
        return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": "Token não configurado"}

    url = f"https://api.apify.com/v2/acts/apify~instagram-post-scraper/runs?token={APIFY_TOKEN}"
    payload = {
        "username": [username],
        "resultsLimit": quantidade,
        "resultsType": "posts",
        "addParentData": False
    }
    headers = {"Content-Type": "application/json"}

    inicio = time.time()

    resposta = None
    for tentativa in range(MAX_RETRIES + 1):
        try:
            resposta = requests.post(url, json=payload, headers=headers, timeout=30)
            break
        except requests.exceptions.RequestException as e:
            if tentativa < MAX_RETRIES:
                time.sleep(3)
            else:
                return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": str(e)}

    if resposta.status_code != 201:
        return {"sucesso": False, "posts": [], "custo_usd": 0, "erro": resposta.text}

    run_id = resposta.json()["data"]["id"]
    status_url = f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}"

    while True:
        tempo_decorrido = time.time() - inicio
        if tempo_decorrido > TIMEOUT_SEGUNDOS:
            return {"sucesso": False, "posts": [], "custo_usd": 0, "run_id": run_id, "erro": "Timeout"}

        try:
            status_resp = requests.get(status_url, timeout=10)
            status = status_resp.json()["data"]["status"]
        except requests.exceptions.RequestException:
            time.sleep(POLLING_INTERVALO)
            continue

        if status == "SUCCEEDED":
            break
        elif status in ["FAILED", "ABORTED", "TIMED-OUT"]:
            return {"sucesso": False, "posts": [], "custo_usd": 0, "run_id": run_id, "erro": f"Status: {status}"}

        time.sleep(POLLING_INTERVALO)

    duracao = int(time.time() - inicio)

    try:
        dataset_id = status_resp.json()["data"]["defaultDatasetId"]
        resultado_url = f"https://api.apify.com/v2/datasets/{dataset_id}/items?token={APIFY_TOKEN}"
        posts = requests.get(resultado_url, timeout=30).json()
    except Exception as e:
        return {"sucesso": False, "posts": [], "custo_usd": 0, "run_id": run_id, "erro": str(e)}

    custo_usd = status_resp.json()["data"].get("usageTotalUsd", 0)

    return {
        "sucesso": True,
        "posts": posts,
        "custo_usd": custo_usd,
        "run_id": run_id,
        "username": username,
        "duracao_seg": duracao
    }


def extrair_e_salvar(username: str, quantidade: int = 10) -> dict:
    from core.supabase_client import (
        buscar_perfil, criar_perfil, atualizar_perfil,
        salvar_postagens, registrar_custo_apify
    )

    resultado = extrair_posts(username, quantidade)
    if not resultado["sucesso"]:
        return resultado

    perfil = buscar_perfil(username)
    if not perfil:
        perfil = criar_perfil(username)

    perfil_id = perfil['id']

    posts_salvos = salvar_postagens(
        perfil_id=perfil_id,
        posts=resultado["posts"],
        custo_usd=resultado["custo_usd"],
        username=username
    )

    registrar_custo_apify(
        perfil_id=perfil_id,
        username=username,
        run_id=resultado["run_id"],
        custo_usd=resultado["custo_usd"],
        posts_coletados=len(resultado["posts"]),
        duracao_seg=resultado.get("duracao_seg")
    )

    custo_atual = perfil.get('custo_acumulado', 0) or 0
    atualizar_perfil(perfil_id, {"custo_acumulado": custo_atual + resultado["custo_usd"]})

    resultado["perfil_id"] = perfil_id
    resultado["posts_salvos"] = posts_salvos
    return resultado
