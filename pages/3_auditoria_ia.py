"""
C.A.I.O. — Auditoria IA
Análises de NLP: tagueamento, sentimento, content gaps, relatórios.
"""

import streamlit as st
import json
from core.auth import exigir_login
from core.supabase_client import (
    listar_todos_perfis, buscar_postagens_por_perfil, get_client
)
from core.analises import (
    executar_tagueamento, executar_sentimento,
    executar_content_gaps, executar_copiloto,
    executar_analise_completa, buscar_analises_por_postagem,
    buscar_analises_por_perfil, contar_analises
)

exigir_login()

st.title("🧠 Auditoria IA")
st.markdown("Analises inteligentes geradas pelo motor de IA do C.A.I.O.")

# Status do Motor
st.markdown("### 🔌 Status do Motor de IA")

col_ia1, col_ia2 = st.columns(2)

ollama_ok = False
with col_ia1:
    st.markdown("**Modo FAST** (Ollama Local)")
    try:
        from core.ia_engine import verificar_conexao
        if verificar_conexao():
            st.success("Ollama conectado — qwen3:8b")
            ollama_ok = True
        else:
            st.warning("Ollama indisponivel. Inicie o servico Ollama.")
    except Exception:
        st.warning("Ollama indisponivel.")

with col_ia2:
    st.markdown("**Modo DEEP** (API Externa)")
    st.info("Sera implementado futuramente.")

total_analises = contar_analises()
st.metric("Total de Analises Realizadas", total_analises)

st.markdown("---")

if not ollama_ok:
    st.warning("Inicie o Ollama para executar analises. As analises anteriores continuam visiveis abaixo.")

perfis = listar_todos_perfis()

if not perfis:
    st.info("Nenhum perfil monitorado. Va em **Nova Varredura** para comecar.")
    st.stop()

opcoes_perfis = {("@" + p['username']): p for p in perfis}
perfil_sel = st.selectbox("Selecione o perfil", options=list(opcoes_perfis.keys()))
perfil = opcoes_perfis[perfil_sel]
perfil_id = perfil['id']

posts = buscar_postagens_por_perfil(perfil_id, limite=50)

if not posts:
    st.info("Nenhuma postagem coletada para este perfil.")
    st.stop()

opcoes_posts = {}
for p in posts:
    label = str(p.get('tipo', 'Post')) + " — " + str(p.get('likes', 0)) + " likes — " + str(p.get('shortcode', ''))[:12]
    opcoes_posts[label] = p

post_sel = st.selectbox("Selecione a postagem", options=list(opcoes_posts.keys()))
postagem = opcoes_posts[post_sel]

with st.expander("📋 Detalhes da Postagem"):
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Tipo:** " + str(postagem.get('tipo', 'N/A')))
        st.write("**Likes:** " + str(postagem.get('likes', 0)))
        st.write("**Comentarios:** " + str(postagem.get('comentarios', 0)))
    with col2:
        st.write("**Formato IA:** " + str(postagem.get('formato_ia', 'Nao analisado')))
        st.write("**Estilo IA:** " + str(postagem.get('estilo_ia', 'Nao analisado')))
        st.write("**Assunto:** " + str(postagem.get('assunto_principal', 'Nao analisado')))
    legenda = postagem.get('legenda', '')
    if legenda:
        st.write("**Legenda:** " + legenda[:300])

st.markdown("---")

# Botões de Análise
st.markdown("### 🚀 Executar Analises")

col_a1, col_a2, col_a3, col_a4 = st.columns(4)

with col_a1:
    btn_tag = st.button("🏷️ Tagueamento", use_container_width=True, disabled=not ollama_ok)
with col_a2:
    btn_sent = st.button("💬 Sentimento", use_container_width=True, disabled=not ollama_ok)
with col_a3:
    btn_gap = st.button("🎯 Content Gap", use_container_width=True, disabled=not ollama_ok)
with col_a4:
    btn_completa = st.button("⚡ Analise Completa", use_container_width=True, type="primary", disabled=not ollama_ok)

# D1
if btn_tag:
    with st.spinner("Executando tagueamento..."):
        resultado = executar_tagueamento(postagem)
    if resultado["sucesso"]:
        st.success("Tagueamento concluido!")
        resp = resultado["resposta"]
        if isinstance(resp, dict):
            col_t1, col_t2, col_t3 = st.columns(3)
            col_t1.metric("Formato", resp.get("formato", "N/A"))
            col_t2.metric("Estilo", resp.get("estilo", "N/A"))
            col_t3.metric("Confianca", str(resp.get("confianca", "N/A")))
        else:
            st.write(resp)
        st.caption("Duracao: " + str(resultado.get("duracao_ms", 0)) + "ms")
    else:
        st.error(str(resultado.get("erro", "Erro desconhecido")))

# D2
if btn_sent:
    with st.spinner("Analisando comentarios..."):
        resultado = executar_sentimento(postagem)
    if resultado["sucesso"]:
        st.success("Analise de sentimento concluida!")
        resp = resultado["resposta"]
        if isinstance(resp, dict):
            col_s1, col_s2, col_s3 = st.columns(3)
            duvidas = resp.get("duvidas", {})
            elogios = resp.get("elogios", {})
            criticas = resp.get("criticas", {})
            col_s1.metric("Duvidas", duvidas.get("quantidade", 0) if isinstance(duvidas, dict) else 0)
            col_s2.metric("Elogios", elogios.get("quantidade", 0) if isinstance(elogios, dict) else 0)
            col_s3.metric("Criticas", criticas.get("quantidade", 0) if isinstance(criticas, dict) else 0)
            st.write("**Assunto Principal:** " + str(resp.get("assunto_principal", "N/A")))
            st.write("**Sentimento Geral:** " + str(resp.get("sentimento_geral", "N/A")))
        else:
            st.write(resp)
    else:
        st.error(str(resultado.get("erro", "Erro desconhecido")))

# D3
if btn_gap:
    with st.spinner("Detectando lacunas de conteudo..."):
        sent_resultado = executar_sentimento(postagem)
        if sent_resultado["sucesso"]:
            resultado = executar_content_gaps(postagem, sent_resultado)
        else:
            resultado = {"sucesso": False, "erro": "Precisa de comentarios para detectar lacunas."}

    if resultado["sucesso"]:
        st.success("Radar de lacunas concluido!")
        resp = resultado["resposta"]
        if isinstance(resp, dict):
            lacunas = resp.get("lacunas", [])
            if lacunas:
                st.markdown("**Lacunas Identificadas:**")
                for lac in lacunas:
                    st.write("• " + str(lac))
            sugestoes = resp.get("sugestoes_conteudo", [])
            if sugestoes:
                st.markdown("**Sugestoes de Conteudo:**")
                for sug in sugestoes:
                    if isinstance(sug, dict):
                        st.write("📌 **" + str(sug.get("titulo", "")) + "** (" + str(sug.get("formato_sugerido", "")) + ")")
                        st.caption(str(sug.get("justificativa", "")))
    else:
        st.error(str(resultado.get("erro", "Erro desconhecido")))

# Análise Completa
if btn_completa:
    with st.spinner("Executando analise completa (D1 + D2 + D3)... Pode levar 30-60 segundos."):
        resultados = executar_analise_completa(postagem)

    st.success("Analise completa finalizada!")

    st.markdown("#### 🏷️ Tagueamento (D1)")
    tag = resultados.get("tagueamento", {})
    if tag and tag.get("sucesso") and isinstance(tag.get("resposta"), dict):
        resp = tag["resposta"]
        col1, col2 = st.columns(2)
        col1.write("**Formato:** " + str(resp.get("formato", "N/A")))
        col2.write("**Estilo:** " + str(resp.get("estilo", "N/A")))
    elif tag:
        st.write(str(tag.get("erro", tag.get("resposta", "Sem resultado"))))

    st.markdown("#### 💬 Sentimento (D2)")
    sent = resultados.get("sentimento", {})
    if sent and sent.get("sucesso") and isinstance(sent.get("resposta"), dict):
        resp = sent["resposta"]
        col1, col2, col3 = st.columns(3)
        duvidas = resp.get("duvidas", {})
        elogios = resp.get("elogios", {})
        criticas = resp.get("criticas", {})
        col1.metric("Duvidas", duvidas.get("quantidade", 0) if isinstance(duvidas, dict) else 0)
        col2.metric("Elogios", elogios.get("quantidade", 0) if isinstance(elogios, dict) else 0)
        col3.metric("Criticas", criticas.get("quantidade", 0) if isinstance(criticas, dict) else 0)
        st.write("**Assunto:** " + str(resp.get("assunto_principal", "N/A")))
    elif sent:
        st.write(str(sent.get("erro", "Sem comentarios")))

    st.markdown("#### 🎯 Content Gaps (D3)")
    gaps = resultados.get("content_gaps", {})
    if gaps and gaps.get("sucesso") and isinstance(gaps.get("resposta"), dict):
        resp = gaps["resposta"]
        for lac in resp.get("lacunas", []):
            st.write("• " + str(lac))
        sugestoes = resp.get("sugestoes_conteudo", [])
        if sugestoes:
            st.markdown("**Sugestoes:**")
            for sug in sugestoes:
                if isinstance(sug, dict):
                    st.write("📌 " + str(sug.get("titulo", "")))
    elif gaps:
        st.caption(str(gaps.get("erro", "Nao executado")))

st.markdown("---")

# D4: Co-Piloto Tradutor
st.markdown("### 📝 Co-Piloto Tradutor (D4)")
st.caption("Gera frases explicativas para as metricas do perfil selecionado.")

if st.button("🤖 Gerar Explicacao das Metricas", disabled=not ollama_ok):
    metricas = {
        "likes": sum(p.get("likes", 0) or 0 for p in posts),
        "comentarios": sum(p.get("comentarios", 0) or 0 for p in posts),
        "salvamentos": sum(p.get("salvamentos", 0) or 0 for p in posts),
        "compartilhamentos": sum(p.get("compartilhamentos", 0) or 0 for p in posts),
        "visualizacoes": sum(p.get("visualizacoes", 0) or 0 for p in posts),
        "tipo": "Misto",
        "engajamento_total": sum(
            (p.get("likes", 0) or 0) + (p.get("comentarios", 0) or 0) for p in posts
        )
    }

    with st.spinner("Gerando explicacao..."):
        resultado = executar_copiloto(metricas, perfil_id=perfil_id)

    if resultado["sucesso"] and isinstance(resultado["resposta"], dict):
        resp = resultado["resposta"]
        st.info("📊 **Interpretacao:** " + str(resp.get("interpretacao", "")))
        st.success("💡 **Recomendacao:** " + str(resp.get("recomendacao", "")))
    elif resultado["sucesso"]:
        st.write(str(resultado["resposta"]))
    else:
        st.error(str(resultado.get("erro", "Erro")))

st.markdown("---")

# Histórico
st.markdown("### 📜 Historico de Analises")

analises = buscar_analises_por_perfil(perfil_id)

if analises:
    for analise in analises[:20]:
        tipo = analise.get('tipo_analise', 'N/A')
        icone = {"tagueamento": "🏷️", "sentimento": "💬", "content_gap": "🎯", "traducao": "📝"}.get(tipo, "📊")
        duracao = analise.get('duracao_ms', 0)
        data = str(analise.get('criado_em', ''))[:19]

        with st.expander(icone + " " + tipo + " — " + data + " (" + str(duracao) + "ms)"):
            resultado = analise.get('resultado', {})
            if isinstance(resultado, dict):
                st.json(resultado)
            else:
                st.write(str(resultado))
else:
    st.info("Nenhuma analise realizada para este perfil ainda.")
