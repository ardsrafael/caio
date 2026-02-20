"""
C.A.I.O. — Módulo Supabase
Conexão com o banco de dados e funções de leitura/escrita.
"""

from supabase import create_client
from dotenv import load_dotenv
from datetime import datetime
import os
import json

load_dotenv()

_client = None


def get_client():
    """Retorna o cliente Supabase (singleton)."""
    global _client
    if _client is None:
        url = os.getenv('SUPABASE_URL')
        key = os.getenv('SUPABASE_KEY')
        if not url or not key:
            raise ValueError("SUPABASE_URL e SUPABASE_KEY devem estar definidos no .env")
        _client = create_client(url, key)
    return _client


# ============================================================
# PERFIS ALVOS
# ============================================================

def buscar_perfil(username: str) -> dict | None:
    """Busca um perfil pelo username. Retorna None se não existir."""
    resp = get_client().table('perfis_alvos').select('*').eq('username', username).execute()
    return resp.data[0] if resp.data else None


def criar_perfil(username: str, **kwargs) -> dict:
    """Cria um novo perfil. Retorna o registro criado."""
    dados = {"username": username, **kwargs}
    resp = get_client().table('perfis_alvos').insert(dados).execute()
    return resp.data[0]


def atualizar_perfil(perfil_id: int, dados: dict) -> dict:
    """Atualiza campos de um perfil existente."""
    resp = get_client().table('perfis_alvos').update(dados).eq('id', perfil_id).execute()
    return resp.data[0] if resp.data else None


def listar_perfis_favoritos() -> list:
    """Retorna perfis marcados como favoritos (Dossiê de Alvos)."""
    resp = get_client().table('perfis_alvos').select('*').eq('favorito', True).execute()
    return resp.data


def listar_todos_perfis() -> list:
    """Retorna todos os perfis cadastrados."""
    resp = get_client().table('perfis_alvos').select('*').order('criado_em', desc=True).execute()
    return resp.data


# ============================================================
# POSTAGENS
# ============================================================

def salvar_postagens(perfil_id: int, posts: list, custo_usd: float, username: str) -> int:
    """
    Salva uma lista de posts extraídos no banco.
    Calcula o custo rateado por post.
    Retorna a quantidade de posts salvos.
    """
    if not posts:
        return 0

    custo_por_post = custo_usd / len(posts) if custo_usd > 0 else 0
    salvos = 0

    for post in posts:
        # Verificar se o post já existe (evitar duplicatas)
        shortcode = post.get('shortCode', post.get('shortcode', ''))
        if shortcode:
            existente = (get_client().table('postagens')
                        .select('id')
                        .eq('perfil_id', perfil_id)
                        .eq('shortcode', shortcode)
                        .execute())
            if existente.data:
                continue  # Post já existe, pular

        registro = {
            "perfil_id": perfil_id,
            "instagram_post_id": post.get('id', ''),
            "shortcode": shortcode,
            "url": post.get('url', ''),
            "tipo": post.get('type', ''),
            "legenda": post.get('caption', ''),
            "likes": post.get('likesCount', 0),
            "comentarios": post.get('commentsCount', 0),
            "visualizacoes": post.get('videoViewCount', post.get('viewCount', 0)),
            "publicado_em": post.get('timestamp', None),
            "custo_rateado_usd": custo_por_post,
            "json_bruto_apify": post,  # JSON completo — substitui SQLite
        }

        try:
            get_client().table('postagens').insert(registro).execute()
            salvos += 1
        except Exception as e:
            print(f"    ⚠️ Erro ao salvar post {shortcode}: {e}")

    return salvos


def buscar_postagens_por_perfil(perfil_id: int, limite: int = 50) -> list:
    """Retorna postagens de um perfil, ordenadas por data."""
    resp = (get_client().table('postagens')
            .select('*')
            .eq('perfil_id', perfil_id)
            .order('publicado_em', desc=True)
            .limit(limite)
            .execute())
    return resp.data


# ============================================================
# FINANCEIRO APIFY
# ============================================================

def registrar_custo_apify(perfil_id: int, username: str, run_id: str,
                          custo_usd: float, posts_coletados: int,
                          tipo_operacao: str = 'extracao_posts',
                          status: str = 'sucesso', duracao_seg: int = None) -> dict:
    """Registra o custo real de uma execução do Apify."""
    registro = {
        "perfil_id": perfil_id,
        "username": username,
        "run_id": run_id,
        "tipo_operacao": tipo_operacao,
        "posts_coletados": posts_coletados,
        "custo_usd": custo_usd,
        "status": status,
        "duracao_seg": duracao_seg,
    }
    resp = get_client().table('financeiro_apify').insert(registro).execute()
    return resp.data[0] if resp.data else registro


def custo_total_acumulado(perfil_id: int = None) -> float:
    """Retorna o custo total acumulado. Se perfil_id, filtra por perfil."""
    query = get_client().table('financeiro_apify').select('custo_usd')
    if perfil_id:
        query = query.eq('perfil_id', perfil_id)
    resp = query.execute()
    return sum(r['custo_usd'] for r in resp.data) if resp.data else 0


def custo_ultima_operacao() -> float:
    """Retorna o custo da execução mais recente."""
    resp = (get_client().table('financeiro_apify')
            .select('custo_usd')
            .order('executado_em', desc=True)
            .limit(1)
            .execute())
    return resp.data[0]['custo_usd'] if resp.data else 0


# ============================================================
# TESTE DIRETO
# ============================================================

if __name__ == "__main__":
    client = get_client()
    print("✅ Supabase conectado!")

    # Verificar todas as tabelas
    tabelas = ['perfis_alvos', 'postagens', 'financeiro_apify',
               'seguidores_rastreados', 'analises_ia', 'configuracoes', 'notificacoes']

    for tabela in tabelas:
        try:
            resp = client.table(tabela).select('*', count='exact').limit(0).execute()
            print(f"    ✅ {tabela} — OK ({resp.count} registros)")
        except Exception as e:
            print(f"    ❌ {tabela} — ERRO: {e}")
