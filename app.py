"""
C.A.I.O. — Central Analítica de Inteligência Oculta
Aplicação principal com autenticação obrigatória.
"""

import streamlit as st

st.set_page_config(
    page_title="C.A.I.O.",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Imports após set_page_config
from core.auth import login, registrar, logout, esta_autenticado, get_user_email


def tela_login():
    """Exibe a tela de login/registro."""
    # Centralizar o formulário
    col_esq, col_centro, col_dir = st.columns([1, 2, 1])

    with col_centro:
        st.markdown("## 🤖 C.A.I.O.")
        st.markdown("**Central Analítica de Inteligência Oculta**")
        st.markdown("---")

        # Abas Login / Criar Conta
        aba_login, aba_registro = st.tabs(["🔑 Entrar", "📝 Criar Conta"])

        with aba_login:
            with st.form("form_login", clear_on_submit=False):
                email = st.text_input("E-mail", placeholder="seu@email.com")
                senha = st.text_input("Senha", type="password", placeholder="Sua senha")
                btn_login = st.form_submit_button("Entrar", use_container_width=True)

                if btn_login:
                    if not email or not senha:
                        st.error("Preencha e-mail e senha.")
                    else:
                        with st.spinner("Autenticando..."):
                            resultado = login(email, senha)

                        if resultado["sucesso"]:
                            st.success("✅ Login realizado com sucesso!")
                            st.rerun()
                        else:
                            st.error(f"❌ {resultado['erro']}")

        with aba_registro:
            with st.form("form_registro", clear_on_submit=True):
                novo_email = st.text_input("E-mail", placeholder="seu@email.com", key="reg_email")
                nova_senha = st.text_input("Senha (mínimo 6 caracteres)", type="password", key="reg_senha")
                confirmar = st.text_input("Confirmar senha", type="password", key="reg_confirmar")
                btn_registro = st.form_submit_button("Criar Conta", use_container_width=True)

                if btn_registro:
                    if not novo_email or not nova_senha:
                        st.error("Preencha todos os campos.")
                    elif nova_senha != confirmar:
                        st.error("As senhas não coincidem.")
                    else:
                        with st.spinner("Criando conta..."):
                            resultado = registrar(novo_email, nova_senha)

                        if resultado["sucesso"]:
                            st.success(f"✅ {resultado['mensagem']}")
                        else:
                            st.error(f"❌ {resultado['erro']}")


def tela_principal():
    """Exibe o conteúdo principal após login."""
    # Sidebar com info do usuário e logout
    with st.sidebar:
        st.markdown(f"👤 **{get_user_email()}**")
        if st.button("🚪 Sair", use_container_width=True):
            logout()
            st.rerun()
        st.markdown("---")

    # Conteúdo principal
    st.title("🤖 C.A.I.O. — Central Analítica de Inteligência Oculta")
    st.success("✅ Sistema operacional. Use o menu lateral para navegar.")

    # Métricas rápidas
    from core.supabase_client import get_client, custo_total_acumulado, custo_ultima_operacao

    col1, col2, col3, col4 = st.columns(4)

    try:
        # Contar perfis
        perfis = get_client().table('perfis_alvos').select('*', count='exact').limit(0).execute()
        col1.metric("📋 Perfis Monitorados", perfis.count)

        # Contar postagens
        posts = get_client().table('postagens').select('*', count='exact').limit(0).execute()
        col2.metric("📊 Postagens Coletadas", posts.count)

        # Custos
        col3.metric("💰 Custo Total (USD)", f"${custo_total_acumulado():.4f}")
        col4.metric("💳 Última Operação (USD)", f"${custo_ultima_operacao():.4f}")

    except Exception as e:
        st.error(f"Erro ao carregar métricas: {e}")

    st.markdown("---")
    st.info("📌 Use o **menu lateral** para acessar: Nova Varredura, Monitoramento, Auditoria IA e Dashboard.")


# ============================================================
# ROTEAMENTO PRINCIPAL
# ============================================================

if esta_autenticado():
    tela_principal()
else:
    tela_login()
