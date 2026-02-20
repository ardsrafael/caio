"""
C.A.I.O. — Monitoramento
Dashboard de engajamento desmembrado e painel financeiro.
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from core.auth import exigir_login
from core.supabase_client import (
    listar_todos_perfis, buscar_postagens_por_perfil,
    custo_total_acumulado, custo_ultima_operacao, get_client
)

exigir_login()

st.title("📊 Monitoramento")

perfis = listar_todos_perfis()

if not perfis:
    st.info("Nenhum perfil monitorado ainda. Va em **Nova Varredura** para comecar.")
    st.stop()

opcoes_perfis = {("@" + p['username']): p for p in perfis}
perfil_selecionado = st.selectbox("Selecione o perfil", options=list(opcoes_perfis.keys()))

perfil = opcoes_perfis[perfil_selecionado]
perfil_id = perfil['id']

# Painel Financeiro
st.markdown("### 💰 Painel Financeiro")

col_f1, col_f2, col_f3 = st.columns(3)

custo_perfil = custo_total_acumulado(perfil_id)
custo_global = custo_total_acumulado()
custo_ultima = custo_ultima_operacao()

col_f1.metric("Custo deste Perfil (USD)", "$" + str(round(custo_perfil, 4)))
col_f2.metric("Custo Total Acumulado (USD)", "$" + str(round(custo_global, 4)))
col_f3.metric("Ultima Operacao (USD)", "$" + str(round(custo_ultima, 4)))

st.markdown("---")

# Postagens
posts = buscar_postagens_por_perfil(perfil_id, limite=100)

if not posts:
    st.info("Nenhuma postagem coletada para este perfil.")
    st.stop()

df = pd.DataFrame(posts)

metricas_num = ['likes', 'comentarios', 'salvamentos', 'compartilhamentos', 'republicacoes', 'visualizacoes']
for col in metricas_num:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

# Engajamento Desmembrado
st.markdown("### 📈 Engajamento Desmembrado")

total_likes = df['likes'].sum()
total_comentarios = df['comentarios'].sum()
total_salvamentos = df['salvamentos'].sum() if 'salvamentos' in df.columns else 0
total_compartilhamentos = df['compartilhamentos'].sum() if 'compartilhamentos' in df.columns else 0
total_republicacoes = df['republicacoes'].sum() if 'republicacoes' in df.columns else 0
total_visualizacoes = df['visualizacoes'].sum() if 'visualizacoes' in df.columns else 0

total_engajamento = total_likes + total_comentarios + total_salvamentos + total_compartilhamentos + total_republicacoes

st.metric("Engajamento Total", "{:,}".format(total_engajamento))

col_e1, col_e2, col_e3, col_e4, col_e5 = st.columns(5)
col_e1.metric("❤️ Curtidas", "{:,}".format(total_likes))
col_e2.metric("💬 Comentarios", "{:,}".format(total_comentarios))
col_e3.metric("🔖 Salvamentos", "{:,}".format(total_salvamentos))
col_e4.metric("🔄 Compartilhamentos", "{:,}".format(total_compartilhamentos))
col_e5.metric("🔁 Republicacoes", "{:,}".format(total_republicacoes))

if total_visualizacoes > 0:
    st.metric("👁️ Visualizacoes Totais", "{:,}".format(total_visualizacoes))

st.markdown("---")

# Gráfico
st.markdown("### 📊 Engajamento por Publicacao")

df_grafico = df[['shortcode', 'tipo', 'likes', 'comentarios']].copy()
df_grafico['label'] = df_grafico.apply(
    lambda r: str(r.get('tipo', 'Post')) + " - " + str(r.get('shortcode', ''))[:8], axis=1
)

fig = go.Figure()
fig.add_trace(go.Bar(name='Curtidas', x=df_grafico['label'], y=df_grafico['likes'], marker_color='#FF6B6B'))
fig.add_trace(go.Bar(name='Comentarios', x=df_grafico['label'], y=df_grafico['comentarios'], marker_color='#4ECDC4'))
fig.update_layout(barmode='group', xaxis_title='Publicacao', yaxis_title='Quantidade', height=400, margin=dict(t=20, b=80))
st.plotly_chart(fig, use_container_width=True)

# Tabela
st.markdown("### 📋 Postagens Coletadas")

colunas_exibir = ['tipo', 'likes', 'comentarios', 'visualizacoes', 'publicado_em', 'url', 'custo_rateado_usd']
colunas_disponiveis = [c for c in colunas_exibir if c in df.columns]
df_exibir = df[colunas_disponiveis].copy()

renomear = {
    'tipo': 'Tipo', 'likes': 'Curtidas', 'comentarios': 'Comentarios',
    'visualizacoes': 'Visualizacoes', 'publicado_em': 'Publicado em',
    'url': 'URL', 'custo_rateado_usd': 'Custo (USD)'
}
df_exibir = df_exibir.rename(columns={k: v for k, v in renomear.items() if k in df_exibir.columns})
st.dataframe(df_exibir, use_container_width=True, hide_index=True)

# Histórico Financeiro
st.markdown("---")
st.markdown("### 📜 Historico Financeiro")

try:
    financeiro = (get_client().table('financeiro_apify')
                  .select('*')
                  .eq('perfil_id', perfil_id)
                  .order('executado_em', desc=True)
                  .limit(20)
                  .execute())

    if financeiro.data:
        df_fin = pd.DataFrame(financeiro.data)
        colunas_fin = ['executado_em', 'tipo_operacao', 'posts_coletados', 'custo_usd', 'duracao_seg', 'status']
        colunas_fin_disp = [c for c in colunas_fin if c in df_fin.columns]
        df_fin_exibir = df_fin[colunas_fin_disp].rename(columns={
            'executado_em': 'Data', 'tipo_operacao': 'Operacao', 'posts_coletados': 'Posts',
            'custo_usd': 'Custo (USD)', 'duracao_seg': 'Duracao (s)', 'status': 'Status'
        })
        st.dataframe(df_fin_exibir, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum registro financeiro para este perfil.")
except Exception as e:
    st.error("Erro ao carregar historico: " + str(e))
