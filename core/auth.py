"""
C.A.I.O. — Módulo de Autenticação
Login, registro e controle de sessão via Supabase Auth.
"""

from core.supabase_client import get_client
import streamlit as st


def login(email: str, senha: str) -> dict:
    """
    Realiza login com email e senha.
    Retorna dict com: sucesso, usuario, erro
    """
    try:
        resposta = get_client().auth.sign_in_with_password({
            "email": email,
            "password": senha
        })
        usuario = resposta.user
        sessao = resposta.session

        # Salvar na sessão do Streamlit
        st.session_state["autenticado"] = True
        st.session_state["user_id"] = usuario.id
        st.session_state["user_email"] = usuario.email
        st.session_state["access_token"] = sessao.access_token

        return {
            "sucesso": True,
            "usuario": {
                "id": usuario.id,
                "email": usuario.email,
            }
        }
    except Exception as e:
        erro_msg = str(e)
        if "Invalid login credentials" in erro_msg:
            erro_msg = "E-mail ou senha incorretos."
        elif "Email not confirmed" in erro_msg:
            erro_msg = "E-mail não confirmado. Verifique sua caixa de entrada."
        return {"sucesso": False, "erro": erro_msg}


def registrar(email: str, senha: str) -> dict:
    """
    Registra novo usuário.
    Retorna dict com: sucesso, usuario, erro
    """
    if len(senha) < 6:
        return {"sucesso": False, "erro": "A senha deve ter pelo menos 6 caracteres."}

    try:
        resposta = get_client().auth.sign_up({
            "email": email,
            "password": senha
        })
        usuario = resposta.user

        return {
            "sucesso": True,
            "usuario": {
                "id": usuario.id,
                "email": usuario.email,
            },
            "mensagem": "Conta criada com sucesso! Faça login para continuar."
        }
    except Exception as e:
        erro_msg = str(e)
        if "already registered" in erro_msg:
            erro_msg = "Este e-mail já está cadastrado."
        return {"sucesso": False, "erro": erro_msg}


def logout():
    """Encerra a sessão do usuário."""
    try:
        get_client().auth.sign_out()
    except Exception:
        pass

    # Limpar sessão do Streamlit
    for chave in ["autenticado", "user_id", "user_email", "access_token"]:
        if chave in st.session_state:
            del st.session_state[chave]


def esta_autenticado() -> bool:
    """Verifica se o usuário está autenticado."""
    return st.session_state.get("autenticado", False)


def get_user_id() -> str | None:
    """Retorna o ID do usuário logado."""
    return st.session_state.get("user_id", None)


def get_user_email() -> str | None:
    """Retorna o email do usuário logado."""
    return st.session_state.get("user_email", None)


def exigir_login():
    """
    Verifica se o usuário está logado. Se não, mostra mensagem e para a execução.
    Usar no início de cada página protegida.
    """
    if not esta_autenticado():
        st.warning("🔒 Acesse o sistema pela página principal para fazer login.")
        st.stop()
