"""
C.A.I.O. — Auditoria IA
Análises de NLP: tagueamento, sentimento, content gaps, relatórios.
Motor de IA será implementado no Bloco D.
"""

import streamlit as st
from core.auth import exigir_login
from core.supabase_client import listar_todos_perfis, buscar_postagens_por_perfil

# Proteção de acesso
exigir_login()

st.title("🧠 Auditoria IA")
st.markdown("Análises inteligentes geradas pelo motor de IA do C.A.I.O.")

# ============================================================
# STATUS DO MOTOR DE IA
# ============================================================

st.markdown("### 🔌 Status do Motor de IA")

col_ia1, col_ia2 = st.columns(2)

with col_ia1:
    st.markdown("**Modo FAST** (Ollama Local)")
    try:
        from core.ia_engine import verificar_conexao
        if verificar_conexao():
            st.success("✅ Ollama conectado — qwen3:8b disponível")
        else:
            st.warning("⚠️ Ollama indisponível. Inicie o serviço Ollama para análises locais.")
    except Exception:
        st.warning("⚠️ Ollama indisponível.")

with col_ia2:
    st.markdown("**Modo DEEP** (API Externa)")
    st.info("🔧 Ainda não configurado. Será implementado no Bloco D.")

st.markdown("---")

# ============================================================
# MÓDULOS DE IA (preparados para implementação)
# ============================================================

st.markdown("### 📋 Módulos Disponíveis")

modulos = [
    {
        "nome": "🏷️ Tagueamento Automático",
        "descricao": "Classifica Formato (tela repartida, edição básica, carrossel) e Estilo (técnico, motivacional, educativo) de cada publicação.",
        "status": "Bloco D1",
        "pronto": False
    },
    {
        "nome": "💬 Leitura Semântica",
        "descricao": "Varre comentários e classifica em: Dúvidas, Elogios (Prova Social) e Críticas. Extrai o assunto principal.",
        "status": "Bloco D2",
        "pronto": False
    },
    {
        "nome": "🎯 Radar de Lacunas (Content Gap)",
        "descricao": "Cruza conteúdo da publicação com dúvidas dos comentários. Lista o que faltou explicar = oportunidade de novo conteúdo.",
        "status": "Bloco D3",
        "pronto": False
    },
    {
        "nome": "📝 Co-Piloto Tradutor",
        "descricao": "Gera 1-2 frases explicativas abaixo de cada gráfico para facilitar interpretação rápida por gestores.",
        "status": "Bloco D4",
        "pronto": False
    },
    {
        "nome": "⚖️ Cross-Validation (Tribunal)",
        "descricao": "Cruza números da Meta com volume real do Apify para validação matemática. Depende da Trilha A.",
        "status": "Bloco D5",
        "pronto": False
    },
]

for mod in modulos:
    status_label = "✅ Ativo" if mod["pronto"] else "🔧 " + mod["status"]
    with st.expander(mod["nome"] + " — " + status_label):
        st.write(mod["descricao"])
        if not mod["pronto"]:
            st.caption("Será implementado na etapa " + mod["status"] + ".")

st.markdown("---")

# ============================================================
# ANÁLISES EXISTENTES (quando houver)
# ============================================================

st.markdown("### 📊 Análises Realizadas")

try:
    from core.supabase_client import get_client
    resp = get_client().table('analises_ia').select('*', count='exact').limit(0).execute()
    if resp.count > 0:
        st.write("Total de análises no banco: **" + str(resp.count) + "**")
    else:
        st.info("Nenhuma análise IA realizada ainda. Os módulos acima serão ativados no Bloco D.")
except Exception:
    st.info("Nenhuma análise IA realizada ainda.")
