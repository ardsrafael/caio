"""
C.A.I.O. — Teste de Integração
Valida todos os componentes do sistema.
"""

import time

print("=" * 60)
print("C.A.I.O. — Teste de Integracao")
print("=" * 60)

# TESTE 1: Supabase
print("\n--- TESTE 1: Supabase ---")
try:
    from core.supabase_client import get_client
    client = get_client()
    tabelas = ['perfis_alvos', 'postagens', 'financeiro_apify',
               'seguidores_rastreados', 'analises_ia', 'configuracoes', 'notificacoes']
    for tabela in tabelas:
        resp = client.table(tabela).select('*', count='exact').limit(0).execute()
        print(f"    {tabela} — OK ({resp.count} registros)")
    print("RESULTADO: Supabase OK")
except Exception as e:
    print(f"RESULTADO: Supabase FALHOU — {e}")

# TESTE 2: Ollama
print("\n--- TESTE 2: Ollama ---")
try:
    from core.ia_engine import verificar_conexao, OLLAMA_MODEL_FAST, OLLAMA_HOST
    print(f"    Host: {OLLAMA_HOST}")
    print(f"    Modelo: {OLLAMA_MODEL_FAST}")
    if verificar_conexao():
        print("RESULTADO: Ollama OK")
    else:
        print("RESULTADO: Ollama INDISPONIVEL (nao bloqueia o sistema)")
except Exception as e:
    print(f"RESULTADO: Ollama FALHOU — {e}")

# TESTE 3: Apify (sem executar)
print("\n--- TESTE 3: Apify ---")
try:
    from core.apify_client import APIFY_TOKEN
    if APIFY_TOKEN:
        print(f"    Token: {APIFY_TOKEN[:10]}...")
        print("RESULTADO: Apify configurado (token presente)")
    else:
        print("RESULTADO: Apify NAO configurado (token ausente)")
except Exception as e:
    print(f"RESULTADO: Apify FALHOU — {e}")

print("\n" + "=" * 60)
print("Teste concluido!")
print("=" * 60)
