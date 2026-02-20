"""
C.A.I.O. — Dashboard
Visão executiva consolidada de todos os perfis monitorados.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from core.auth import exigir_login
from core.supabase_client import (
    listar_todos_perfis, buscar_postagens_por_perfil,
    custo_total_acumulado, get_client
)

# Proteção de acesso
exigir_login()

st.title("📈 Dashboard")
st.markdown("Visão executiva consolidada do C.A.I.O.")

# ============================================================
# MÉTRICAS GLOBAIS
# ============================================================

try:
    perfis = listar_todos_perfis()
    total_perfis = len(perfis)

    posts_resp = get_client().table('postagens').select('*', count='exact').limit(0).execute()
    total_posts = posts_resp.count

    custo_global = custo_total_acumulado()

    # Totais de engajamento
    engajamento_resp = get_client().table('postagens').select('likes, comentarios, visualizacoes').execute()
    total_likes = sum(p.get('likes', 0) or 0 for p in engajamento_resp.data)
    total_comentarios = sum(p.get('comentarios', 0) or 0 for p in engajamento_resp.data)
    total_visualizacoes = sum(p.get('visualizacoes', 0) or 0 for p in engajamento_resp.data)

except Exception as e:
    st.error(f"Erro ao carregar dados: {e}")
    st.stop()

# Cards de métricas
col1, col2, col3, col4 = st.columns(4)
col1.metric("📋 Perfis", total_perfis, help="Total de perfis monitorados no sistema.")
col2.metric("📊 Postagens", total_posts, help="Total de publicações coletadas de todos os perfis.")
col3.metric("❤️ Curtidas Total", f"{total_likes:,}", help="Soma de curtidas de todas as postagens.")
col4.metric("💰 Investido (USD)", f"${custo_global:.4f}", help="Custo total real de todas as extrações via Apify.")

st.markdown("---")

if not perfis:
    st.info("Nenhum dado para exibir. Faça sua primeira extração em **Nova Varredura**.")
    st.stop()

# ============================================================
# ENGAJAMENTO POR PERFIL
# ============================================================

st.markdown("### 📊 Engajamento por Perfil")

dados_perfis = []
for perfil in perfis:
    posts = buscar_postagens_por_perfil(perfil['id'], limite=100)
    if posts:
        df_p = pd.DataFrame(posts)
        for col in ['likes', 'comentarios', 'visualizacoes']:
            if col in df_p.columns:
                df_p[col] = pd.to_numeric(df_p[col], errors='coerce').fillna(0)

        dados_perfis.append({
            'Perfil': f"@{perfil['username']}",
            'Posts': len(posts),
            'Curtidas': int(df_p['likes'].sum()),
            'Comentários': int(df_p['comentarios'].sum()),
            'Visualizações': int(df_p.get('visualizacoes', pd.Series([0])).sum()),
            'Custo (USD)': float(perfil.get('custo_acumulado', 0) or 0),
        })

if dados_perfis:
    df_perfis = pd.DataFrame(dados_perfis)

    # Gráfico de barras empilhadas
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Curtidas', x=df_perfis['Perfil'], y=df_perfis['Curtidas'], marker_color='#FF6B6B'))
    fig.add_trace(go.Bar(name='Comentários', x=df_perfis['Perfil'], y=df_perfis['Comentários'], marker_color='#4ECDC4'))

    fig.update_layout(
        barmode='group',
        yaxis_title='Quantidade',
        height=400,
        margin=dict(t=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )

    st.plotly_chart(fig, use_container_width=True)

    # Tabela resumo
    st.markdown("### 📋 Resumo por Perfil")
    st.dataframe(df_perfis, use_container_width=True, hide_index=True)

st.markdown("---")

# ============================================================
# TOP POSTS
# ============================================================

st.markdown("### 🏆 Top Posts (Mais Curtidos)")

try:
    top_posts = (get_client().table('postagens')
                 .select('*, perfis_alvos(username)')
                 .order('likes', desc=True)
                 .limit(10)
                 .execute())

    if top_posts.data:
        for i, post in enumerate(top_posts.data):
            perfil_info = post.get('perfis_alvos', {})
            username_post = perfil_info.get('username', 'N/A') if perfil_info else 'N/A'

            col_t1, col_t2, col_t3, col_t4, col_t5 = st.columns([1, 2, 2, 2, 2])
            col_t1.write(f"**#{i+1}**")
            col_t2.write(f"@{username_post}")
            col_t3.write(f"❤️ {post.get('likes', 0):,}")
            col_t4.write(f"💬 {post.get('comentarios', 0):,}")
            url = post.get('url', '')
            if url:
                col_t5.link_button("🔗 Ver", url, use_container_width=True)
    else:
        st.info("Nenhum post coletado ainda.")

except Exception as e:
    st.warning(f"Erro ao carregar top posts: {e}")

# ============================================================
# HISTÓRICO FINANCEIRO GLOBAL
# ============================================================

st.markdown("---")
st.markdown("### 💰 Histórico Financeiro Global")

try:
    financeiro = (get_client().table('financeiro_apify')
                  .select('executado_em, username, custo_usd, posts_coletados')
                  .order('executado_em', desc=True)
                  .limit(50)
                  .execute())

    if financeiro.data:
        df_fin = pd.DataFrame(financeiro.data)
        df_fin['custo_usd'] = pd.to_numeric(df_fin['custo_usd'], errors='coerce')
        df_fin['executado_em'] = pd.to_datetime(df_fin['executado_em'])

        # Gráfico de custo ao longo do tempo
        fig_custo = px.line(
            df_fin.sort_values('executado_em'),
            x='executado_em',
            y='custo_usd',
            title='Custo por Operação ao Longo do Tempo',
            labels={'executado_em': 'Data', 'custo_usd': 'Custo (USD)'},
            markers=True
        )
        fig_custo.update_layout(height=300, margin=dict(t=40))
        st.plotly_chart(fig_custo, use_container_width=True)

except Exception as e:
    st.warning(f"Erro ao carregar histórico financeiro: {e}")
