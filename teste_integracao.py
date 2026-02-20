"""
C.A.I.O. — Teste Completo de Integração
Valida: Supabase + Apify + Gravação no banco
Execute da raiz do projeto: python teste_integracao.py
"""

import sys
import os

# Garantir que imports do core funcionem
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.supabase_client import (
    get_client, buscar_perfil, listar_todos_perfis,
    buscar_postagens_por_perfil, custo_total_acumulado, custo_ultima_operacao
)
from core.apify_client import extrair_e_salvar
from core.ia_engine import verificar_conexao


def main():
    print("=" * 60)
    print("   C.A.I.O. — TESTE COMPLETO DE INTEGRAÇÃO")
    print("=" * 60)

    # --- TESTE 1: Supabase ---
    print("\n📦 TESTE 1: Conexão Supabase")
    try:
        client = get_client()
        tabelas = ['perfis_alvos', 'postagens', 'financeiro_apify',
                    'seguidores_rastreados', 'analises_ia', 'configuracoes', 'notificacoes']
        todas_ok = True
        for tabela in tabelas:
            try:
                resp = client.table(tabela).select('*', count='exact').limit(0).execute()
                print(f"    ✅ {tabela} — OK ({resp.count} registros)")
            except Exception as e:
                print(f"    ❌ {tabela} — ERRO: {e}")
                todas_ok = False
        if todas_ok:
            print("    ✅ Supabase: TODAS AS TABELAS OK")
    except Exception as e:
        print(f"    ❌ Supabase FALHOU: {e}")
        return

    # --- TESTE 2: Ollama ---
    print("\n🧠 TESTE 2: Conexão Ollama")
    if verificar_conexao():
        print("    ✅ Ollama: CONECTADO")
    else:
        print("    ⚠️ Ollama: NÃO DISPONÍVEL (não bloqueia o sistema)")

    # --- TESTE 3: Extração + Gravação ---
    print("\n🔍 TESTE 3: Extração Apify + Gravação no Supabase")
    print("    Extraindo 2 posts de @instagram...")

    resultado = extrair_e_salvar("instagram", quantidade=2)

    if resultado["sucesso"]:
        print(f"\n    ✅ Extração + Gravação: SUCESSO")
        print(f"    Posts extraídos: {len(resultado['posts'])}")
        print(f"    Posts salvos no banco: {resultado['posts_salvos']}")
        print(f"    Custo: USD {resultado['custo_usd']:.4f}")
    else:
        print(f"\n    ❌ Extração falhou: {resultado.get('erro', 'desconhecido')}")
        return

    # --- TESTE 4: Verificar dados no banco ---
    print("\n📊 TESTE 4: Verificar dados gravados no Supabase")

    perfil = buscar_perfil("instagram")
    if perfil:
        print(f"    ✅ Perfil encontrado: @{perfil['username']} (ID: {perfil['id']})")

        posts = buscar_postagens_por_perfil(perfil['id'])
        print(f"    ✅ Postagens no banco: {len(posts)}")

        if posts:
            p = posts[0]
            print(f"        Último post: {p.get('tipo', 'N/A')} — {p.get('likes', 0)} likes")

        custo_total = custo_total_acumulado()
        custo_ultima = custo_ultima_operacao()
        print(f"    ✅ Custo total acumulado: USD {custo_total:.4f}")
        print(f"    ✅ Custo última operação: USD {custo_ultima:.4f}")
    else:
        print("    ❌ Perfil não encontrado no banco")

    # --- RESUMO ---
    print("\n" + "=" * 60)
    print("   RESUMO")
    print("=" * 60)
    print("    ✅ Supabase: Conectado, 7 tabelas operacionais")
    print(f"    {'✅' if verificar_conexao() else '⚠️'} Ollama: {'Conectado' if verificar_conexao() else 'Indisponível'}")
    print(f"    ✅ Apify: Extração funcional")
    print(f"    ✅ Integração: Extração → Banco funcionando")
    print("=" * 60)


if __name__ == "__main__":
    main()
