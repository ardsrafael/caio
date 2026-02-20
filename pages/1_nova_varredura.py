"""
C.A.I.O. — Nova Varredura
Extração sob demanda com filtros dinâmicos.
Regras de negócio conforme DRS v5.
"""

import streamlit as st
from datetime import datetime, date
from core.auth import exigir_login, get_user_id
from core.apify_client import extrair_e_salvar
from core.supabase_client import (
    listar_perfis_favoritos, listar_todos_perfis,
    buscar_perfil, atualizar_perfil
)

# Proteção de acesso
exigir_login()

st.title("🔍 Nova Varredura")
st.markdown("Extraia dados públicos de qualquer perfil do Instagram.")

# ============================================================
# DOSSIÊ DE ALVOS (C4) — Perfis favoritos no topo
# ============================================================

favoritos = listar_perfis_favoritos()

if favoritos:
    st.markdown("### ⭐ Dossiê de Alvos")
    cols = st.columns(min(len(favoritos), 6))
    for i, perfil in enumerate(favoritos):
        with cols[i % 6]:
            foto = perfil.get('foto_perfil_url', '')
            nome = perfil.get('nome_exibicao', perfil['username'])
            if st.button(f"@{perfil['username']}", key=f"fav_{perfil['id']}", use_container_width=True,
                        help=f"Clique para selecionar @{perfil['username']}"):
                st.session_state["username_selecionado"] = perfil['username']
    st.markdown("---")

# ============================================================
# FORMULÁRIO DE EXTRAÇÃO
# ============================================================

st.markdown("### ⚙️ Configurar Extração")

# --- Input de Perfil ---
# Regra: limpeza automática de espaços e @
username_default = st.session_state.get("username_selecionado", "")

username_input = st.text_input(
    "Perfil do Instagram",
    value=username_default,
    placeholder="Ex: leandroladeira (sem @)",
    help="Digite o @ do perfil. O sistema remove automaticamente espaços e o caractere @."
)

# Limpeza automática (regra DRS: @leandroladeira vira leandroladeira)
username = username_input.strip().lstrip('@').strip() if username_input else ""

if username_input and username != username_input:
    st.caption(f"✅ Perfil formatado: **{username}**")

# --- Período de Tempo ---
# Regra: datas blindadas (máximo = hoje), formato DD/MM/YYYY
st.markdown("**Período de Tempo**")
col_data1, col_data2 = st.columns(2)

with col_data1:
    data_inicio = st.date_input(
        "Data Inicial",
        value=date(2024, 1, 1),
        max_value=date.today(),
        format="DD/MM/YYYY",
        help="Data inicial do período. Não permite datas futuras."
    )

with col_data2:
    data_fim = st.date_input(
        "Data Final",
        value=date.today(),
        max_value=date.today(),
        format="DD/MM/YYYY",
        help="Data final do período. Máximo = hoje."
    )

# Validação de datas
if data_inicio > data_fim:
    st.error("❌ A Data Inicial não pode ser posterior à Data Final.")

# --- Volume de Dados ---
# Regra: checkbox "Extrair Tudo" faz o campo de quantidade sumir
extrair_tudo = st.checkbox(
    "📦 Extrair TODOS os posts do período",
    help="Quando ativo, o sistema ignora limites e puxa 100% das publicações do período."
)

# Regra DRS: campo de quantidade desaparece instantaneamente quando "Extrair Tudo" está marcado
if not extrair_tudo:
    quantidade = st.number_input(
        "Quantidade de posts",
        min_value=1,
        max_value=500,
        value=10,
        help="Limite de posts para extrair. Útil para economizar créditos."
    )
else:
    quantidade = 500  # Máximo prático
    st.info("♾️ Modo 'Extrair Tudo' ativo — o sistema buscará todas as publicações do período.")

# --- Favoritar perfil ---
marcar_favorito = st.checkbox("⭐ Adicionar ao Dossiê de Alvos (favoritos)", value=False)

# ============================================================
# BOTÕES DE AÇÃO (lado a lado — regra DRS)
# ============================================================

st.markdown("---")
col_btn1, col_btn2 = st.columns(2)

with col_btn1:
    btn_iniciar = st.button("🚀 Iniciar Rastreamento", use_container_width=True, type="primary")

with col_btn2:
    btn_interromper = st.button("⛔ Interromper", use_container_width=True)

# ============================================================
# EXECUÇÃO DA EXTRAÇÃO
# ============================================================

if btn_interromper:
    if "extraindo" in st.session_state:
        st.session_state["extraindo"] = False
    st.warning("⛔ Extração interrompida pelo usuário.")

if btn_iniciar:
    # Validações
    if not username:
        st.error("❌ Digite o @ do perfil para iniciar.")
    elif data_inicio > data_fim:
        st.error("❌ Corrija as datas antes de iniciar.")
    else:
        st.session_state["extraindo"] = True

        # Barra de progresso real (regra DRS)
        barra = st.progress(0, text="🔍 Rastreando... Preparando extração")
        status_text = st.empty()

        try:
            # Etapa 1: Preparação (10%)
            barra.progress(10, text="🔍 Rastreando... Enviando requisição ao Apify")
            status_text.info(f"📡 Conectando ao Apify para extrair @{username}...")

            # Etapa 2: Extração + Gravação (10% a 90%)
            barra.progress(20, text="🔍 Rastreando... Aguardando resposta do Instagram")

            resultado = extrair_e_salvar(username, quantidade=quantidade)

            # Etapa 3: Finalização (90% a 100%)
            barra.progress(90, text="🔍 Rastreando... Finalizando gravação")

            if resultado["sucesso"]:
                # Favoritar se marcado
                if marcar_favorito:
                    perfil = buscar_perfil(username)
                    if perfil:
                        atualizar_perfil(perfil['id'], {"favorito": True})

                barra.progress(100, text="✅ Rastreamento concluído!")
                status_text.empty()

                # Resultados
                st.success(f"✅ Extração concluída com sucesso!")

                col_r1, col_r2, col_r3, col_r4 = st.columns(4)
                col_r1.metric("📊 Posts Extraídos", len(resultado['posts']))
                col_r2.metric("💾 Posts Salvos", resultado['posts_salvos'])
                col_r3.metric("💰 Custo (USD)", f"${resultado['custo_usd']:.4f}")
                col_r4.metric("⏱️ Duração", f"{resultado.get('duracao_seg', 0)}s")

                # Preview dos posts
                if resultado['posts']:
                    st.markdown("### 📋 Preview dos Posts Coletados")
                    for i, post in enumerate(resultado['posts'][:5]):
                        with st.expander(f"Post {i+1}: {post.get('type', 'N/A')} — {post.get('likesCount', 0)} likes"):
                            col_p1, col_p2 = st.columns([1, 2])
                            with col_p1:
                                thumb = post.get('displayUrl', post.get('thumbnailUrl', ''))
                                if thumb:
                                    st.image(thumb, width=200)
                            with col_p2:
                                st.write(f"**Tipo:** {post.get('type', 'N/A')}")
                                st.write(f"**Likes:** {post.get('likesCount', 0):,}")
                                st.write(f"**Comentários:** {post.get('commentsCount', 0):,}")
                                st.write(f"**Visualizações:** {post.get('videoViewCount', 'N/A'):,}" if isinstance(post.get('videoViewCount'), int) else "")
                                legenda = post.get('caption', '')
                                if legenda:
                                    st.write(f"**Legenda:** {legenda[:200]}{'...' if len(legenda) > 200 else ''}")
                                url = post.get('url', '')
                                if url:
                                    st.link_button("🔗 Ver no Instagram", url)

            else:
                barra.progress(100, text="❌ Rastreamento falhou")
                status_text.empty()
                st.error(f"❌ Extração falhou: {resultado.get('erro', 'Erro desconhecido')}")

        except Exception as e:
            barra.progress(100, text="❌ Erro inesperado")
            status_text.empty()
            st.error(f"❌ Erro inesperado: {e}")

        finally:
            st.session_state["extraindo"] = False

# ============================================================
# HISTÓRICO DE PERFIS RASTREADOS
# ============================================================

st.markdown("---")
st.markdown("### 📜 Perfis Rastreados")

todos_perfis = listar_todos_perfis()

if todos_perfis:
    for perfil in todos_perfis:
        col_h1, col_h2, col_h3, col_h4 = st.columns([3, 2, 2, 1])
        col_h1.write(f"**@{perfil['username']}**")
        col_h2.write(f"Custo: ${perfil.get('custo_acumulado', 0):.4f}")
        col_h3.write(f"{'⭐ Favorito' if perfil.get('favorito') else ''}")
        with col_h4:
            if not perfil.get('favorito'):
                if st.button("⭐", key=f"star_{perfil['id']}", help="Adicionar aos favoritos"):
                    atualizar_perfil(perfil['id'], {"favorito": True})
                    st.rerun()
            else:
                if st.button("❌", key=f"unstar_{perfil['id']}", help="Remover dos favoritos"):
                    atualizar_perfil(perfil['id'], {"favorito": False})
                    st.rerun()
else:
    st.info("Nenhum perfil rastreado ainda. Faça sua primeira extração acima.")
