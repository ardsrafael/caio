"""
C.A.I.O. — Monitoramento
Dashboard de engajamento desmembrado e painel financeiro.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from core.auth import exigir_login
from core.supabase_client import (
    listar_todos_perfis, buscar_postagens_por_perfil,
    custo_total_acumulado, custo_ultima_operacao, get_client
)

# Proteção de acesso
exigir_login()

st.title("📊 Monitoramento")

# ============================================================
# SELEÇÃO DE PERFIL
# ============================================================

perfis = listar_todos_perfis()

if not perfis:
    st.info("Nenhum perfil monitorado ainda. Vá em **Nova Varredura** para começar.")
    st.stop()

# Seletor de perfil
opcoes_perfis = {f"@{p['username']}": p for p in perfis}
perfil_selecionado = st.selectbox(
    "Selecione o perfil",
    options=list(opcoes_perfis.keys()),
    help="Escolha o perfil para visualizar as métricas."
)

perfil = opcoes_perfis[perfil_selecionado]
perfil_id = perfil['id']

# ============================================================
# PAINEL FINANCEIRO (regra DRS: custo real, sem estimativas)
# ============================================================

st.markdown("### 💰 Painel Financeiro")

col_f1, col_f2, col_f3 = st.columns(3)

custo_perfil = custo_total_acumulado(perfil_id)
custo_global = custo_total_acumulado()
custo_ultima = custo_ultima_operacao()

col_f1.metric(
    "Custo deste Perfil (USD)",
    f"${custo_perfil:.4f}",
    help="Custo total acumulado em todas as extrações deste perfil. Valor real cobrado pela API do Apify."
)
col_f2.metric(
    "Custo Total Acumulado (USD)",
    f"${custo_global:.4f}",
    help="Somatório de todos os gastos reais com a API de todas as sessões e relatórios."
)
col_f3.metric(
    "Última Operação (USD)",
    f"${custo_ultima:.4f}",
    help="Valor real em USD cobrado pela API do Apify na execução mais recente."
)

st.markdown("---")

# ============================================================
# POSTAGENS E ENGAJAMENTO
# ============================================================

posts = buscar_postagens_por_perfil(perfil_id, limite=100)

if not posts:
    st.info(f"Nenhuma postagem coletada para @{perfil['username']}. Faça uma extração em **Nova Varredura**.")
    st.stop()

df = pd.DataFrame(posts)

# Garantir tipos numéricos
metricas_num = ['likes', 'comentarios', 'salvamentos', 'compartilhamentos', 'republicacoes', 'visualizacoes']
for col in metricas_num:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

# ============================================================
# DESMEMBRAMENTO DO ENGAJAMENTO (regra DRS)
# ============================================================

st.markdown("### 📈 Engajamento Desmembrado")

# Totais
total_likes = df['likes'].sum()
total_comentarios = df['comentarios'].sum()
total_salvamentos = df['salvamentos'].sum() if 'salvamentos' in df.columns else 0
total_compartilhamentos = df['compartilhamentos'].sum() if 'compartilhamentos' in df.columns else 0
total_republicacoes = df['republicacoes'].sum() if 'republicacoes' in df.columns else 0
total_visualizacoes = df['visualizacoes'].sum() if 'visualizacoes' in df.columns else 0

total_engajamento = total_likes + total_comentarios + total_salvamentos + total_compartilhamentos + total_republicacoes

# Engajamento total + desmembrado
st.metric(
    "Engajamento Total",
    f"{total_engajamento:,}",
    help="Soma de: curtidas + comentários + salvamentos + compartilhamentos + republicações."
)

col_e1, col_e2, col_e3, col_e4, col_e5 = st.columns(5)
col_e1.metric("❤️ Curtidas", f"{total_likes:,}", help="Total de curtidas em todas as postagens coletadas.")
col_e2.metric("💬 Comentários", f"{total_comentarios:,}", help="Total de comentários em todas as postagens coletadas.")
col_e3.metric("🔖 Salvamentos", f"{total_salvamentos:,}", help="Vezes que o conteúdo foi salvo. Indica intenção de consumir depois.")
col_e4.metric("🔄 Compartilhamentos", f"{total_compartilhamentos:,}", help="Vezes que o conteúdo foi compartilhado nos Stories ou Direct.")
col_e5.metric("🔁 Republicações", f"{total_republicacoes:,}", help="Vezes que o conteúdo foi republicado por outros perfis.")

if total_visualizacoes > 0:
    st.metric("👁️ Visualizações Totais", f"{total_visualizacoes:,}", help="Total de visualizações em vídeos/reels.")

st.markdown("---")

# ============================================================
# GRÁFICO DE ENGAJAMENTO POR POST
# ============================================================

st.markdown("### 📊 Engajamento por Publicação")

# Preparar dados para gráfico
df_grafico = df[['shortcode', 'tipo', 'likes', 'comentarios', 'publicado_em']].copy()
df_grafico['label'] = df_grafico.apply(
    lambda r: f"{r.get('tipo', 'Post')} - {r.get('shortcode', '')[:8]}", axis=1
)

fig = go.Figure()
fig.add_trace(go.Bar(name='Curtidas', x=df_grafico['label'], y=df_grafico['likes'], marker_color='#FF6B6B'))
fig.add_trace(go.Bar(name='Comentários', x=df_grafico['label'], y=df_grafico['comentarios'], marker_color='#4ECDC4'))

fig.update_layout(
    barmode='group',
    xaxis_title='Publicação',
    yaxis_title='Quantidade',
    height=400,
    margin=dict(t=20, b=80),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)

st.plotly_chart(fig, use_container_width=True)

# ============================================================
# TABELA DE POSTAGENS
# ============================================================

st.markdown("### 📋 Postagens Coletadas")

# Selecionar colunas relevantes
colunas_exibir = ['tipo', 'likes', 'comentarios', 'visualizacoes', 'publicado_em', 'url', 'custo_rateado_usd']
colunas_disponiveis = [c for c in colunas_exibir if c in df.columns]

df_exibir = df[colunas_disponiveis].copy()

# Renomear colunas para PT-BR
renomear = {
    'tipo': 'Tipo',
    'likes': 'Curtidas',
    'comentarios': 'Comentários',
    'visualizacoes': 'Visualizações',
    'publicado_em': 'Publicado em',
    'url': 'URL',
    'custo_rateado_usd': 'Custo (USD)'
}
df_exibir = df_exibir.rename(columns={k: v for k, v in renomear.items() if k in df_exibir.columns})

st.dataframe(df_exibir, use_container_width=True, hide_index=True)

# ============================================================
# LOG FINANCEIRO DETALHADO
# ============================================================

st.markdown("---")
st.markdown("### 📜 Histórico Financeiro")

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
            'executado_em': 'Data',
            'tipo_operacao': 'Operação',
            'posts_coletados': 'Posts',
            'custo_usd': 'Custo (USD)',
            'duracao_seg': 'Duração (s)',
            'status': 'Status'
        })
        st.dataframe(df_fin_exibir, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum registro financeiro para este perfil.")

except Exception as e:
    st.error(f"Erro ao carregar histórico financeiro: {e}")
