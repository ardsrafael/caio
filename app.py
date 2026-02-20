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

from core.auth import login, registrar, logout, esta_autenticado, get_user_email


def tela_login():
    col_esq, col_centro, col_dir = st.columns([1, 2, 1])

    with col_centro:
        st.markdown("## 🤖 C.A.I.O.")
        st.markdown("**Central Analítica de Inteligência Oculta**")
        st.markdown("---")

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
                            st.success("Login realizado com sucesso!")
                            st.rerun()
                        else:
                            st.error(resultado['erro'])

        with aba_registro:
            with st.form("form_registro", clear_on_submit=True):
                novo_email = st.text_input("E-mail", placeholder="seu@email.com", key="reg_email")
                nova_senha = st.text_input("Senha (minimo 6 caracteres)", type="password", key="reg_senha")
                confirmar = st.text_input("Confirmar senha", type="password", key="reg_confirmar")
                btn_registro = st.form_submit_button("Criar Conta", use_container_width=True)

                if btn_registro:
                    if not novo_email or not nova_senha:
                        st.error("Preencha todos os campos.")
                    elif nova_senha != confirmar:
                        st.error("As senhas nao coincidem.")
                    else:
                        with st.spinner("Criando conta..."):
                            resultado = registrar(novo_email, nova_senha)
                        if resultado["sucesso"]:
                            st.success(resultado['mensagem'])
                        else:
                            st.error(resultado['erro'])


def tela_principal():
    with st.sidebar:
        st.markdown("👤 **" + str(get_user_email()) + "**")
        if st.button("🚪 Sair", use_container_width=True):
            logout()
            st.rerun()
        st.markdown("---")

    st.title("🤖 C.A.I.O. — Central Analítica de Inteligência Oculta")
    st.success("Sistema operacional. Use o menu lateral para navegar.")

    from core.supabase_client import get_client, custo_total_acumulado, custo_ultima_operacao

    col1, col2, col3, col4 = st.columns(4)

    try:
        perfis = get_client().table('perfis_alvos').select('*', count='exact').limit(0).execute()
        col1.metric("📋 Perfis Monitorados", perfis.count)

        posts = get_client().table('postagens').select('*', count='exact').limit(0).execute()
        col2.metric("📊 Postagens Coletadas", posts.count)

        col3.metric("💰 Custo Total (USD)", "$" + str(round(custo_total_acumulado(), 4)))
        col4.metric("💳 Última Operação (USD)", "$" + str(round(custo_ultima_operacao(), 4)))

    except Exception as e:
        st.error("Erro ao carregar metricas: " + str(e))

    st.markdown("---")
    st.info("📌 Use o **menu lateral** para acessar: Nova Varredura, Monitoramento, Auditoria IA e Dashboard.")


if esta_autenticado():
    tela_principal()
else:
    tela_login()
