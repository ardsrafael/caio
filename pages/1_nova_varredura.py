"""
C.A.I.O. — Nova Varredura
Extração sob demanda com filtros dinâmicos.
"""

import streamlit as st
from datetime import datetime, date
from core.auth import exigir_login, get_user_id
from core.apify_client import extrair_e_salvar
from core.supabase_client import (
    listar_perfis_favoritos, listar_todos_perfis,
    buscar_perfil, atualizar_perfil
)

exigir_login()

st.title("🔍 Nova Varredura")
st.markdown("Extraia dados publicos de qualquer perfil do Instagram.")

# Dossiê de Alvos
favoritos = listar_perfis_favoritos()

if favoritos:
    st.markdown("### ⭐ Dossiê de Alvos")
    cols = st.columns(min(len(favoritos), 6))
    for i, perfil in enumerate(favoritos):
        with cols[i % 6]:
            if st.button("@" + perfil['username'], key="fav_" + str(perfil['id']), use_container_width=True):
                st.session_state["username_selecionado"] = perfil['username']
    st.markdown("---")

# Formulário
st.markdown("### ⚙️ Configurar Extração")

username_default = st.session_state.get("username_selecionado", "")
username_input = st.text_input("Perfil do Instagram", value=username_default, placeholder="Ex: leandroladeira (sem @)")
username = username_input.strip().lstrip('@').strip() if username_input else ""

if username_input and username != username_input:
    st.caption("Perfil formatado: **" + username + "**")

st.markdown("**Período de Tempo**")
col_data1, col_data2 = st.columns(2)

with col_data1:
    data_inicio = st.date_input("Data Inicial", value=date(2024, 1, 1), max_value=date.today(), format="DD/MM/YYYY")

with col_data2:
    data_fim = st.date_input("Data Final", value=date.today(), max_value=date.today(), format="DD/MM/YYYY")

if data_inicio > data_fim:
    st.error("A Data Inicial nao pode ser posterior a Data Final.")

extrair_tudo = st.checkbox("📦 Extrair TODOS os posts do periodo")

if not extrair_tudo:
    quantidade = st.number_input("Quantidade de posts", min_value=1, max_value=500, value=10)
else:
    quantidade = 500
    st.info("Modo 'Extrair Tudo' ativo.")

marcar_favorito = st.checkbox("⭐ Adicionar ao Dossiê de Alvos (favoritos)", value=False)

st.markdown("---")
col_btn1, col_btn2 = st.columns(2)

with col_btn1:
    btn_iniciar = st.button("🚀 Iniciar Rastreamento", use_container_width=True, type="primary")
with col_btn2:
    btn_interromper = st.button("⛔ Interromper", use_container_width=True)

if btn_interromper:
    st.warning("Extração interrompida pelo usuario.")

if btn_iniciar:
    if not username:
        st.error("Digite o @ do perfil para iniciar.")
    elif data_inicio > data_fim:
        st.error("Corrija as datas antes de iniciar.")
    else:
        barra = st.progress(0, text="Preparando extracao...")
        status_text = st.empty()

        try:
            barra.progress(10, text="Enviando requisicao ao Apify...")
            status_text.info("Conectando ao Apify para extrair @" + username + "...")

            barra.progress(20, text="Aguardando resposta do Instagram...")
            resultado = extrair_e_salvar(username, quantidade=quantidade)

            barra.progress(90, text="Finalizando gravacao...")

            if resultado["sucesso"]:
                if marcar_favorito:
                    perfil = buscar_perfil(username)
                    if perfil:
                        atualizar_perfil(perfil['id'], {"favorito": True})

                barra.progress(100, text="Rastreamento concluido!")
                status_text.empty()

                st.success("Extracao concluida com sucesso!")

                col_r1, col_r2, col_r3, col_r4 = st.columns(4)
                col_r1.metric("📊 Posts Extraidos", len(resultado['posts']))
                col_r2.metric("💾 Posts Salvos", resultado['posts_salvos'])
                col_r3.metric("💰 Custo (USD)", "$" + str(round(resultado['custo_usd'], 4)))
                col_r4.metric("⏱️ Duracao", str(resultado.get('duracao_seg', 0)) + "s")

                if resultado['posts']:
                    st.markdown("### 📋 Preview dos Posts Coletados")
                    for i, post in enumerate(resultado['posts'][:5]):
                        with st.expander("Post " + str(i+1) + ": " + str(post.get('type', 'N/A')) + " — " + str(post.get('likesCount', 0)) + " likes"):
                            st.write("**Tipo:** " + str(post.get('type', 'N/A')))
                            st.write("**Likes:** " + str(post.get('likesCount', 0)))
                            st.write("**Comentarios:** " + str(post.get('commentsCount', 0)))
                            legenda = post.get('caption', '')
                            if legenda:
                                st.write("**Legenda:** " + legenda[:200])
                            url = post.get('url', '')
                            if url:
                                st.link_button("🔗 Ver no Instagram", url)
            else:
                barra.progress(100, text="Rastreamento falhou")
                status_text.empty()
                st.error("Extracao falhou: " + str(resultado.get('erro', 'Erro desconhecido')))

        except Exception as e:
            barra.progress(100, text="Erro inesperado")
            status_text.empty()
            st.error("Erro inesperado: " + str(e))

# Histórico
st.markdown("---")
st.markdown("### 📜 Perfis Rastreados")

todos_perfis = listar_todos_perfis()

if todos_perfis:
    for perfil in todos_perfis:
        col_h1, col_h2, col_h3, col_h4 = st.columns([3, 2, 2, 1])
        col_h1.write("**@" + perfil['username'] + "**")
        col_h2.write("Custo: $" + str(round(perfil.get('custo_acumulado', 0) or 0, 4)))
        col_h3.write("⭐ Favorito" if perfil.get('favorito') else "")
        with col_h4:
            if not perfil.get('favorito'):
                if st.button("⭐", key="star_" + str(perfil['id'])):
                    atualizar_perfil(perfil['id'], {"favorito": True})
                    st.rerun()
            else:
                if st.button("❌", key="unstar_" + str(perfil['id'])):
                    atualizar_perfil(perfil['id'], {"favorito": False})
                    st.rerun()
else:
    st.info("Nenhum perfil rastreado ainda. Faca sua primeira extracao acima.")
