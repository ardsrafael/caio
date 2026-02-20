"""
C.A.I.O. — Módulo de Análises
Orquestra as análises de IA e salva resultados no Supabase.
"""

from core.ia_engine import (
    taguear_post, analisar_sentimento_comentarios,
    detectar_content_gaps, traduzir_metricas
)
from core.supabase_client import get_client
import json


def executar_tagueamento(postagem: dict) -> dict:
    resultado = taguear_post(
        legenda=postagem.get('legenda', ''),
        tipo=postagem.get('tipo', ''),
        likes=postagem.get('likes', 0),
        comentarios=postagem.get('comentarios', 0)
    )

    if not resultado["sucesso"]:
        return resultado

    resposta = resultado["resposta"]

    _salvar_analise(
        postagem_id=postagem['id'],
        perfil_id=postagem['perfil_id'],
        tipo_analise='tagueamento',
        modelo=resultado.get('modelo', ''),
        modo=resultado.get('modo', 'fast'),
        resultado_json=resposta,
        duracao_ms=resultado.get('duracao_ms', 0)
    )

    dados_atualizar = {}
    if isinstance(resposta, dict):
        if 'formato' in resposta:
            dados_atualizar['formato_ia'] = resposta['formato']
        if 'estilo' in resposta:
            dados_atualizar['estilo_ia'] = resposta['estilo']

    if dados_atualizar:
        try:
            get_client().table('postagens').update(dados_atualizar).eq('id', postagem['id']).execute()
        except Exception as e:
            print("Erro ao atualizar postagem:", e)

    return resultado


def executar_sentimento(postagem: dict) -> dict:
    comentarios_brutos = postagem.get('comentarios_brutos') or postagem.get('json_bruto_apify', {})
    comentarios_texto = ""

    if isinstance(comentarios_brutos, list):
        comentarios_texto = "\n".join([
            c.get('text', '') for c in comentarios_brutos[:30] if isinstance(c, dict)
        ])
    elif isinstance(comentarios_brutos, dict):
        json_bruto = postagem.get('json_bruto_apify', {})
        if isinstance(json_bruto, dict):
            comments = json_bruto.get('latestComments', [])
            if comments:
                comentarios_texto = "\n".join([
                    c.get('text', '') for c in comments[:30] if isinstance(c, dict)
                ])

    if not comentarios_texto:
        return {
            "sucesso": False,
            "resposta": None,
            "erro": "Sem comentarios disponiveis para analise."
        }

    resultado = analisar_sentimento_comentarios(
        comentarios_texto=comentarios_texto,
        legenda=postagem.get('legenda', '')
    )

    if not resultado["sucesso"]:
        return resultado

    resposta = resultado["resposta"]

    _salvar_analise(
        postagem_id=postagem['id'],
        perfil_id=postagem['perfil_id'],
        tipo_analise='sentimento',
        modelo=resultado.get('modelo', ''),
        modo=resultado.get('modo', 'fast'),
        resultado_json=resposta,
        duracao_ms=resultado.get('duracao_ms', 0)
    )

    dados_atualizar = {}
    if isinstance(resposta, dict):
        sentimento_resumo = {}
        for cat in ['duvidas', 'elogios', 'criticas']:
            if cat in resposta and isinstance(resposta[cat], dict):
                sentimento_resumo[cat] = resposta[cat].get('quantidade', 0)
        if sentimento_resumo:
            dados_atualizar['sentimento_resumo'] = sentimento_resumo
        if 'assunto_principal' in resposta:
            dados_atualizar['assunto_principal'] = resposta['assunto_principal']

    if dados_atualizar:
        try:
            get_client().table('postagens').update(dados_atualizar).eq('id', postagem['id']).execute()
        except Exception as e:
            print("Erro ao atualizar postagem:", e)

    return resultado


def executar_content_gaps(postagem: dict, sentimento_resultado: dict = None) -> dict:
    duvidas = []
    assunto = ""

    if sentimento_resultado and isinstance(sentimento_resultado.get('resposta'), dict):
        resp = sentimento_resultado['resposta']
        duvidas_data = resp.get('duvidas', {})
        if isinstance(duvidas_data, dict):
            duvidas = duvidas_data.get('exemplos', [])
        assunto = resp.get('assunto_principal', '')

    if not duvidas:
        return {
            "sucesso": False,
            "resposta": None,
            "erro": "Sem duvidas identificadas. Execute a analise de sentimento primeiro."
        }

    resultado = detectar_content_gaps(
        legenda=postagem.get('legenda', ''),
        duvidas=duvidas,
        assunto=assunto
    )

    if not resultado["sucesso"]:
        return resultado

    _salvar_analise(
        postagem_id=postagem['id'],
        perfil_id=postagem['perfil_id'],
        tipo_analise='content_gap',
        modelo=resultado.get('modelo', ''),
        modo=resultado.get('modo', 'fast'),
        resultado_json=resultado['resposta'],
        duracao_ms=resultado.get('duracao_ms', 0)
    )

    if isinstance(resultado['resposta'], dict):
        lacunas = resultado['resposta'].get('lacunas', [])
        if lacunas:
            try:
                get_client().table('postagens').update({
                    'content_gaps': lacunas
                }).eq('id', postagem['id']).execute()
            except Exception as e:
                print("Erro ao atualizar postagem:", e)

    return resultado


def executar_copiloto(metricas: dict, perfil_id: int = None) -> dict:
    resultado = traduzir_metricas(metricas)

    if not resultado["sucesso"]:
        return resultado

    _salvar_analise(
        postagem_id=None,
        perfil_id=perfil_id,
        tipo_analise='traducao',
        modelo=resultado.get('modelo', ''),
        modo=resultado.get('modo', 'fast'),
        resultado_json=resultado['resposta'],
        duracao_ms=resultado.get('duracao_ms', 0)
    )

    return resultado


def executar_analise_completa(postagem: dict) -> dict:
    resultados = {
        "tagueamento": None,
        "sentimento": None,
        "content_gaps": None
    }

    resultados["tagueamento"] = executar_tagueamento(postagem)
    resultados["sentimento"] = executar_sentimento(postagem)

    if resultados["sentimento"] and resultados["sentimento"].get("sucesso"):
        resultados["content_gaps"] = executar_content_gaps(postagem, resultados["sentimento"])

    return resultados


def _salvar_analise(postagem_id, perfil_id, tipo_analise, modelo, modo, resultado_json, duracao_ms):
    try:
        registro = {
            "tipo_analise": tipo_analise,
            "modelo_usado": modelo,
            "modo": modo,
            "resultado": resultado_json if isinstance(resultado_json, dict) else {"texto": str(resultado_json)},
            "duracao_ms": duracao_ms,
        }
        if postagem_id:
            registro["postagem_id"] = postagem_id
        if perfil_id:
            registro["perfil_id"] = perfil_id

        get_client().table('analises_ia').insert(registro).execute()
    except Exception as e:
        print("Erro ao salvar analise:", e)


def buscar_analises_por_postagem(postagem_id: int) -> list:
    try:
        resp = (get_client().table('analises_ia')
                .select('*')
                .eq('postagem_id', postagem_id)
                .order('criado_em', desc=True)
                .execute())
        return resp.data
    except Exception:
        return []


def buscar_analises_por_perfil(perfil_id: int) -> list:
    try:
        resp = (get_client().table('analises_ia')
                .select('*')
                .eq('perfil_id', perfil_id)
                .order('criado_em', desc=True)
                .limit(50)
                .execute())
        return resp.data
    except Exception:
        return []


def contar_analises() -> int:
    try:
        resp = get_client().table('analises_ia').select('*', count='exact').limit(0).execute()
        return resp.count
    except Exception:
        return 0
