"""
src/dashboard/paginas.py
===========================
Páginas do dashboard. Cada função recebe `ctx`, um dicionário com:
  dados      - tabelas do banco já filtradas pelos filtros globais
  dados_full - tabelas sem filtro (usadas pelo assistente)
  base       - BaseConhecimento dos dados filtrados
  meta       - metadados do modelo mais recente (ou None)
  ref        - texto de referência para o cabeçalho
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from config.settings import MODEL_FEATURES, MODELS_DIR, REPORTS_DIR
from src.assistant import EXEMPLOS_PERGUNTAS, Assistente
from src.assistant.base import METRICAS, NOMES_FATORES, SENSORES, nome_fator
from src.assistant.formatacao import brl, brl_compacto, horas, num, pct
from src.dashboard import graficos as g
from src.dashboard.componentes import (
    bloco_acao,
    cabecalho,
    escapar_md,
    faixa_kpis,
    legenda_status,
    quadro_planta,
    status_texto,
    tabela,
)
from src.dashboard.theme import ORDEM_STATUS, badge_html

CONFIG = g.CONFIG


def _sem_dados(texto: str = "Sem dados para os filtros atuais.") -> None:
    st.info(texto + " Ajuste os filtros na barra lateral ou rode o pipeline (`python main.py`).")


def _plot(fig) -> None:
    if fig is not None:
        st.plotly_chart(fig, width="stretch", config=CONFIG, theme=None)


# ---------------------------------------------------------------------
# Visão geral
# ---------------------------------------------------------------------
def pagina_visao_geral(ctx: dict) -> None:
    base = ctx["base"]
    visao = base.visao
    cabecalho("Visão geral", "Situação da planta agora e onde agir primeiro", ctx["ref"])
    if len(visao) == 0 or "risco_falha" not in visao.columns:
        _sem_dados()
        return

    st.subheader("Quadro da planta")
    quadro_planta(visao)
    legenda_status(visao["classificacao_risco"].value_counts().to_dict())

    r = base.resumo_kpis()
    em_risco = sum(r.get("por_status", {}).get(s, 0) for s in ("Crítico", "Alto risco"))
    faixa_kpis([
        {"rotulo": "Em alto risco ou crítico", "valor": f"{em_risco} de {r['equipamentos']}",
         "nota": "equipamentos", "alerta": em_risco > 0},
        {"rotulo": "Disponibilidade média", "valor": pct(r.get("disponibilidade_media"), 1)},
        {"rotulo": "MTBF médio", "valor": horas(r.get("mtbf_medio"))},
        {"rotulo": "MTTR médio", "valor": horas(r.get("mttr_medio"), 1)},
        {"rotulo": "Falhas registradas", "valor": num(r.get("falhas"))},
        {"rotulo": "Custo de manutenção", "valor": brl_compacto(r.get("custo_total"))},
        {"rotulo": "Manutenções corretivas", "valor": pct(r.get("pct_corretiva")), "nota": "do total",
         "alerta": (r.get("pct_corretiva") or 0) > 30},
    ])

    criticos = base.criticos()
    if len(criticos):
        st.subheader("Onde agir primeiro")
        for linha in criticos.head(3).itertuples():
            acoes = base.recomendacoes(linha.equipamento)
            primeira = acoes[0] if acoes else "Programar inspeção."
            segunda = f" {acoes[1]}" if len(acoes) > 1 else ""
            bloco_acao(f"**{linha.equipamento}** — {pct(linha.risco_falha)}, {linha.classificacao_risco}. "
                       f"{primeira}{segunda}", urgente=linha.classificacao_risco == "Crítico")

    c1, c2 = st.columns(2)
    with c1:
        _plot(g.matriz_risco_criticidade(visao))
    with c2:
        if len(base.historico):
            _plot(g.falhas_por_mes(base.historico))


# ---------------------------------------------------------------------
# Equipamentos (lista + ficha)
# ---------------------------------------------------------------------
def pagina_equipamentos(ctx: dict) -> None:
    base = ctx["base"]
    visao = base.visao
    cabecalho("Equipamentos", "Ficha completa de cada equipamento", ctx["ref"])
    if len(visao) == 0:
        _sem_dados()
        return

    ordenados = visao.sort_values("risco_falha", ascending=False)["equipamento"].tolist()
    escolhido = st.session_state.get("equip_sel")
    if escolhido not in ordenados:
        escolhido = ordenados[0]
    tag = st.selectbox("Equipamento", ordenados, index=ordenados.index(escolhido),
                       format_func=lambda t: f"{t} — {pct(base.linha(t)['risco_falha'])} "
                                             f"({base.linha(t)['classificacao_risco']})")
    st.session_state["equip_sel"] = tag
    info = base.status_equipamento(tag)

    c1, c2, c3 = st.columns([1.25, 1, 1.25])
    with c1:
        st.markdown(f"<div class='mai-ficha-tag'>{tag}</div>", unsafe_allow_html=True)
        st.markdown(badge_html(info["classificacao_risco"], grande=True), unsafe_allow_html=True)
        st.markdown(f"<div class='mai-ficha-sub'>{info.get('tipo_equipamento', '')} na área "
                    f"{info.get('area', '')}, criticidade {str(info.get('criticidade', '')).lower()}.<br>"
                    f"{info.get('posicao_ranking', '–')}º maior risco de {info.get('total_equipamentos', '–')}.</div>",
                    unsafe_allow_html=True)
        ag = base.agendamento(tag)
        if ag:
            st.markdown("")
            bloco_acao("**Manutenção imediata**" if ag["imediato"] else
                       f"**Agendar até {ag['data_limite']}** (janela de {ag['dias']} dias)",
                       urgente=ag["imediato"])
    with c2:
        _plot(g.medidor_risco(info["risco_falha"], info["classificacao_risco"]))
    with c3:
        faixa_kpis([
            {"rotulo": "MTBF", "valor": horas(info.get("mtbf_horas"))},
            {"rotulo": "MTTR", "valor": horas(info.get("mttr_horas"), 1)},
        ])
        faixa_kpis([
            {"rotulo": "Disponibilidade", "valor": pct(info.get("disponibilidade_pct"), 1),
             "alerta": (info.get("disponibilidade_pct") or 100) < 97},
            {"rotulo": "Falhas", "valor": num(info.get("numero_falhas"))},
            {"rotulo": "Custo total", "valor": brl_compacto(info.get("custo_total"))},
        ])

    st.subheader("Por que este risco")
    fatores = info["fatores_lista"]
    itens = []
    for s in SENSORES[:4]:
        valor = info.get(s)
        if valor is None:
            continue
        media = visao[s].mean()
        dif = (valor - media) / media * 100 if media else 0
        nome = METRICAS[s].nome.capitalize()
        itens.append({"rotulo": nome + (" — fator do modelo" if s in fatores else ""),
                      "valor": f"{num(valor, 2 if s in ('vibracao', 'pressao') else 1)} {METRICAS[s].unidade}",
                      "nota": f"{'+' if dif >= 0 else ''}{num(dif, 0)}% vs. média da planta",
                      "alerta": s in fatores and dif > 15})
    if itens:
        faixa_kpis(itens)
    st.caption("Fatores do modelo: " + (", ".join(nome_fator(f) for f in fatores) or "não disponível")
               + ". Eles indicam o que mais pesa na previsão, não uma causa confirmada.")

    st.subheader("O que fazer")
    for i, acao in enumerate(base.recomendacoes(tag)):
        bloco_acao(acao, urgente=(i == 0 and info["classificacao_risco"] == "Crítico"))
    if st.button(f"Perguntar ao assistente sobre o {tag}", icon=":material/chat:"):
        st.session_state["pergunta_pendente"] = f"Qual o risco do {tag} e por quê?"
        st.session_state["pagina_destino"] = "Assistente"
        st.rerun()

    hist = base.historico
    hist_eq = hist[hist["equipamento"] == tag] if len(hist) else hist
    if len(hist_eq):
        st.subheader("Histórico")
        variaveis = [v for v in ["vibracao", "temperatura", "corrente", "pressao"] if v in hist_eq.columns]
        _plot(g.tendencia_sensores(hist_eq, variaveis, {v: f"{METRICAS[v].nome.capitalize()} ({METRICAS[v].unidade})"
                                                        for v in variaveis}))
        c1, c2 = st.columns(2)
        with c1:
            comp = base.falhas_por_componente(tag)
            if len(comp):
                _plot(g.barras_simples(comp.head(8), "componente", "falhas", "Falhas por componente", horizontal=True))
        with c2:
            st.markdown("**Últimas falhas**")
            recentes = base.falhas_recentes(tag, 8)
            if len(recentes):
                recentes = recentes.copy()
                recentes["data"] = pd.to_datetime(recentes["data"]).dt.strftime("%d/%m/%Y")
                tabela(recentes.rename(columns={"data": "Data", "componente": "Componente",
                                                "tempo_parada": "Horas paradas", "custo_manutencao": "Custo (R$)"}))
            else:
                st.caption("Sem falhas registradas.")

    with st.expander("Todos os equipamentos"):
        lista = visao.sort_values("risco_falha", ascending=False)
        cols = [c for c in ["equipamento", "area", "tipo_equipamento", "criticidade", "risco_falha", "classificacao_risco",
                            "mtbf_horas", "disponibilidade_pct", "numero_falhas", "custo_total"] if c in lista.columns]
        lista = lista[cols].copy()
        lista["classificacao_risco"] = lista["classificacao_risco"].map(status_texto)
        tabela(lista.rename(columns={"equipamento": "Equipamento", "area": "Área", "tipo_equipamento": "Tipo",
                                     "criticidade": "Criticidade", "risco_falha": "Risco (%)",
                                     "classificacao_risco": "Status", "mtbf_horas": "MTBF (h)",
                                     "disponibilidade_pct": "Disponibilidade (%)", "numero_falhas": "Falhas",
                                     "custo_total": "Custo (R$)"}))


# ---------------------------------------------------------------------
# Manutenção preditiva
# ---------------------------------------------------------------------
def pagina_preditiva(ctx: dict) -> None:
    base = ctx["base"]
    visao = base.visao
    cabecalho("Manutenção preditiva", "Plano de manutenção priorizado pelo risco e pela criticidade", ctx["ref"])
    if len(visao) == 0 or "risco_falha" not in visao.columns:
        _sem_dados()
        return
    contagem = visao["classificacao_risco"].value_counts().to_dict()
    faixa_kpis([{"rotulo": s, "valor": contagem.get(s, 0), "nota": "equipamentos",
                 "alerta": s in ("Crítico", "Alto risco") and contagem.get(s, 0) > 0} for s in ORDEM_STATUS])

    st.subheader("Plano de manutenção")
    plano = base.plano_agendamento()
    if len(plano):
        extra = visao[["equipamento", "area", "criticidade", "principais_fatores"]
                      + (["prioridade"] if "prioridade" in visao.columns else [])]
        plano = plano.merge(extra, on="equipamento", how="left")
        plano["classificacao_risco"] = plano["classificacao_risco"].map(status_texto)
        plano["principais_fatores"] = plano["principais_fatores"].fillna("").map(
            lambda f: ", ".join(nome_fator(x) for x in f.split(";") if x.strip()))
        if "prioridade" in plano.columns:
            plano = plano.sort_values("prioridade", ascending=False, na_position="last")
        tabela(plano.rename(columns={"equipamento": "Equipamento", "risco_falha": "Risco (%)",
                                     "classificacao_risco": "Status", "prazo": "Prazo", "area": "Área",
                                     "criticidade": "Criticidade", "principais_fatores": "Fatores",
                                     "prioridade": "Prioridade"}), altura=36 * (len(plano) + 1) + 4)
        st.caption("Prazos por faixa de risco: Crítico imediato · Alto risco 7 dias · Atenção 21 dias · Normal 60 dias. "
                   "A prioridade combina o risco com a criticidade operacional.")

    c1, c2 = st.columns(2)
    with c1:
        _plot(g.ranking_risco(visao))
    with c2:
        _plot(g.matriz_risco_criticidade(visao))

    alertas = ctx["dados"]["alertas"]
    if len(alertas):
        with st.expander(f"Alertas ativos ({len(alertas)})"):
            for a in alertas.sort_values("prioridade", ascending=False).itertuples():
                st.markdown(f"- **[{a.nivel}]** {escapar_md(a.mensagem)}")


# ---------------------------------------------------------------------
# Confiabilidade
# ---------------------------------------------------------------------
def pagina_confiabilidade(ctx: dict) -> None:
    base = ctx["base"]
    ind = ctx["dados"]["indicadores"]
    cabecalho("Confiabilidade", "Quanto os equipamentos falham e quanto demoram a voltar", ctx["ref"])
    if len(ind) == 0:
        _sem_dados()
        return
    r = base.resumo_kpis()
    pior_mtbf = ind.loc[ind["mtbf_horas"].idxmin()] if ind["mtbf_horas"].notna().any() else None
    faixa_kpis([
        {"rotulo": "MTBF médio", "valor": horas(r.get("mtbf_medio"))},
        {"rotulo": "MTTR médio", "valor": horas(r.get("mttr_medio"), 1)},
        {"rotulo": "Disponibilidade média", "valor": pct(r.get("disponibilidade_media"), 1)},
        {"rotulo": "Downtime total", "valor": horas(r.get("downtime"))},
        {"rotulo": "Pior MTBF", "valor": pior_mtbf["equipamento"] if pior_mtbf is not None else "N/D",
         "nota": horas(pior_mtbf["mtbf_horas"]) if pior_mtbf is not None else "", "alerta": True},
    ])
    c1, c2 = st.columns(2)
    with c1:
        _plot(g.pareto_falhas(ind))
    with c2:
        _plot(g.mtbf_mttr(ind, base.visao))
    c1, c2 = st.columns(2)
    with c1:
        comp = base.falhas_por_componente()
        if len(comp):
            _plot(g.barras_simples(comp, "componente", "falhas", "Falhas por componente", horizontal=True))
    with c2:
        disp = ind[["equipamento", "disponibilidade_pct"]]
        fig = g.barras_simples(disp, "equipamento", "disponibilidade_pct", "Disponibilidade por equipamento",
                               horizontal=True, formato=".1f", sufixo="%")
        fig.add_vline(x=97, line_dash="dot", line_color=g.STATUS_COLORS["Alto risco"],
                      annotation_text="meta 97%", annotation_position="top")
        fig.update_xaxes(range=[min(90, disp["disponibilidade_pct"].min() - 1), 100.5])
        _plot(fig)


# ---------------------------------------------------------------------
# Custos
# ---------------------------------------------------------------------
def pagina_custos(ctx: dict) -> None:
    base = ctx["base"]
    ind = ctx["dados"]["indicadores"]
    hist = base.historico
    cabecalho("Custos", "Para onde vai o dinheiro da manutenção", ctx["ref"])
    if len(ind) == 0:
        _sem_dados()
        return
    total = ind["custo_total"].sum()
    corr = ind["custo_corretiva"].sum()
    prev = ind["custo_preventiva"].sum()
    falhas = ind["numero_falhas"].sum()
    faixa_kpis([
        {"rotulo": "Custo total", "valor": brl_compacto(total)},
        {"rotulo": "Corretiva", "valor": brl_compacto(corr), "nota": f"{pct(corr / total * 100 if total else 0)} do total",
         "alerta": corr > prev},
        {"rotulo": "Preventiva", "valor": brl_compacto(prev), "nota": f"{pct(prev / total * 100 if total else 0)} do total"},
        {"rotulo": "Corretiva ÷ preventiva", "valor": f"{num(corr / prev, 1)}×" if prev else "N/D",
         "nota": "cada R$ 1 em preventiva", "alerta": prev and corr / prev > 1},
        {"rotulo": "Custo médio por falha", "valor": brl(corr / falhas, 0) if falhas else "N/D"},
    ])
    if len(hist) and "tipo_manutencao" in hist.columns:
        _plot(g.custo_mensal_por_tipo(hist))
    c1, c2 = st.columns([1.3, 1])
    with c1:
        _plot(g.custo_por_equipamento(ind))
    with c2:
        area = base.agrupar("area", "custo_total")
        if len(area):
            _plot(g.barras_simples(area, "area", "custo_total", "Custo por área", horizontal=True,
                                   prefixo="R$ ", formato=",.0f"))


# ---------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------
def _importancias(meta: dict) -> dict | None:
    try:
        import joblib

        caminho = MODELS_DIR / f"modelo_falha_{meta['versao']}.pkl"
        modelo = joblib.load(caminho)
        if hasattr(modelo, "feature_importances_"):
            return dict(sorted(zip(meta.get("features", MODEL_FEATURES), modelo.feature_importances_),
                               key=lambda x: x[1], reverse=True))
    except Exception:
        return None
    return None


@st.cache_data(show_spinner=False)
def _importancias_cache(versao: str, data_treino: str, features: tuple) -> dict | None:
    return _importancias({"versao": versao, "features": list(features)})


def pagina_modelo(ctx: dict) -> None:
    meta = ctx["meta"]
    cabecalho("Modelo de machine learning", "Como o risco de falha é calculado e o quanto ele acerta", ctx["ref"])
    if not meta:
        st.info("Nenhum modelo treinado ainda. Rode `python main.py`.")
        return
    m = meta["metricas"]
    faixa_kpis([
        {"rotulo": "Modelo em uso", "valor": meta["algoritmo"],
         "nota": f"versão {meta['versao']}, treinado em {pd.Timestamp(meta['data_treinamento']).strftime('%d/%m/%Y')}"},
        {"rotulo": "Recall (falhas detectadas)", "valor": pct(m["recall"] * 100)},
        {"rotulo": "Precision (alertas corretos)", "valor": pct(m["precision"] * 100)},
        {"rotulo": "F1-score", "valor": num(m["f1_score"], 2)},
        {"rotulo": "ROC-AUC", "valor": num(m.get("roc_auc"), 2)},
        {"rotulo": "PR-AUC", "valor": num(m.get("pr_auc"), 2)},
    ])
    st.markdown(
        f"Em linguagem simples: **de cada 100 falhas reais, o modelo antecipa {m['recall'] * 100:.0f}**. "
        f"E de cada 100 alertas que ele gera, **{m['precision'] * 100:.0f} viram falha de fato**. "
        "Os demais são alarmes falsos, o preço de detectar mais falhas. "
        "Ajustar esse equilíbrio (o threshold) está previsto na Sprint 2."
    )
    st.caption("Métricas calculadas sobre dados sintéticos: validam o pipeline, não o desempenho em equipamentos reais.")

    c1, c2 = st.columns(2)
    with c1:
        if all(k in m for k in ("verdadeiros_positivos", "falsos_positivos", "verdadeiros_negativos", "falsos_negativos")):
            _plot(g.matriz_confusao(m["verdadeiros_positivos"], m["falsos_positivos"],
                                    m["verdadeiros_negativos"], m["falsos_negativos"]))
    with c2:
        imp = _importancias_cache(meta["versao"], meta["data_treinamento"],
                                  tuple(meta.get("features", MODEL_FEATURES)))
        if imp:
            _plot(g.importancia_variaveis(imp, NOMES_FATORES))
        else:
            figura = REPORTS_DIR / "figures" / "feature_importance.png"
            if figura.exists():
                st.image(str(figura))

    arq = REPORTS_DIR / "metrics" / "metricas_modelos.json"
    if arq.exists():
        with open(arq, encoding="utf-8") as f:
            comp = json.load(f)
        escolhido = comp.pop("modelo_selecionado", None)
        linhas = []
        for nome, v in comp.items():
            if isinstance(v, dict):
                linhas.append({"Modelo": nome + (" (selecionado)" if nome == escolhido else ""),
                               "Recall": v.get("recall"), "Precision": v.get("precision"), "F1": v.get("f1_score"),
                               "ROC-AUC": v.get("roc_auc"), "PR-AUC": v.get("pr_auc"),
                               "Falhas não detectadas": v.get("falsos_negativos"),
                               "Alarmes falsos": v.get("falsos_positivos")})
        if linhas:
            st.subheader("Comparação dos modelos testados")
            tabela(pd.DataFrame(linhas).round(3))
    with st.expander("Variáveis usadas pelo modelo"):
        st.write(", ".join(nome_fator(f) for f in meta.get("features", MODEL_FEATURES)))
        st.caption("Custo, tempo de parada, componente e tipo de manutenção não entram no modelo, "
                   "porque só são conhecidos depois da falha (evita data leakage).")


# ---------------------------------------------------------------------
# Assistente
# ---------------------------------------------------------------------
def _chave_api() -> str | None:
    import os

    try:
        chave = st.secrets.get("ANTHROPIC_API_KEY")
        if chave:
            return chave
    except Exception:
        pass
    return os.environ.get("ANTHROPIC_API_KEY")


def _render_mensagem(msg: dict, indice: int) -> None:
    with st.chat_message(msg["role"], avatar=":material/person:" if msg["role"] == "user" else ":material/build:"):
        st.markdown(escapar_md(msg["content"]))
        if msg.get("grafico") is not None:
            fig = g.de_especificacao(msg["grafico"])
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config=CONFIG, key=f"graf_{indice}", theme=None)
        if msg.get("tabela") is not None and len(msg["tabela"]):
            with st.expander("Ver tabela"):
                tabela(msg["tabela"].round(2))
        if msg.get("fonte") == "ia":
            st.caption("Resposta do modo IA, com números consultados nos dados do pipeline.")


def pagina_assistente(ctx: dict) -> None:
    chave = _chave_api()
    tem_ia = bool(chave)
    cabecalho("Assistente de manutenção", "Pergunte em português sobre risco, causas, ações, KPIs e custos", ctx["ref"])

    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        usar_ia = st.toggle("Usar IA (Claude)", value=tem_ia, disabled=not tem_ia,
                            help="Com a IA, o assistente entende perguntas livres e combina várias consultas. "
                                 "Para ativar, defina ANTHROPIC_API_KEY (variável de ambiente ou .streamlit/secrets.toml). "
                                 "Sem chave, tudo funciona no modo local, offline e sem custo.")
    assinatura = (usar_ia, ctx["assinatura_dados"])
    if st.session_state.get("assistente_assinatura") != assinatura:
        st.session_state["assistente"] = Assistente(ctx["dados_full"], usar_ia=usar_ia, api_key=chave)
        st.session_state["assistente_assinatura"] = assinatura
    assistente: Assistente = st.session_state["assistente"]
    with c1:
        if assistente.modo == "ia":
            st.markdown(f"<span class='mai-modo'>Modo IA · {assistente.ia.modelo}</span>", unsafe_allow_html=True)
        else:
            motivo = "sem chave de API configurada" if not tem_ia else ("IA desligada" if not usar_ia else "IA indisponível")
            st.markdown(f"<span class='mai-modo local'>Modo local · offline ({motivo})</span>", unsafe_allow_html=True)
    with c2:
        st.download_button("Baixar relatório", data=assistente.relatorio(), icon=":material/download:",
                           file_name=f"relatorio_maintenance_ai_{pd.Timestamp.now():%Y%m%d_%H%M}.txt",
                           mime="text/plain", width="stretch")
    with c3:
        if st.button("Limpar conversa", icon=":material/delete:", width="stretch"):
            st.session_state["chat"] = []
            st.session_state["chat_contexto"] = {}
            st.rerun()

    chat = st.session_state.setdefault("chat", [])
    contexto = st.session_state.setdefault("chat_contexto", {})

    if not chat:
        st.markdown("Comece por uma destas perguntas ou escreva a sua:")
        cols = st.columns(3)
        for i, exemplo in enumerate(EXEMPLOS_PERGUNTAS[:9]):
            if cols[i % 3].button(exemplo, key=f"ex_{i}", width="stretch"):
                st.session_state["pergunta_pendente"] = exemplo
                st.rerun()

    for i, msg in enumerate(chat):
        _render_mensagem(msg, i)

    if chat and chat[-1]["role"] == "assistant" and chat[-1].get("sugestoes"):
        sugestoes = chat[-1]["sugestoes"][:4]
        cols = st.columns(len(sugestoes))
        for i, s in enumerate(sugestoes):
            if cols[i].button(s, key=f"sug_{len(chat)}_{i}", width="stretch"):
                st.session_state["pergunta_pendente"] = s
                st.rerun()

    pergunta = st.chat_input("Ex.: Quais bombas estão em alto risco?")
    pergunta = pergunta or st.session_state.pop("pergunta_pendente", None)
    if pergunta:
        historico = [{"role": m["role"], "content": m["content"]} for m in chat]
        chat.append({"role": "user", "content": pergunta})
        with st.spinner("Consultando os dados..."):
            resposta = assistente.responder(pergunta, contexto, historico)
        st.session_state["chat_contexto"] = resposta.contexto or contexto
        chat.append({"role": "assistant", "content": resposta.texto, "tabela": resposta.tabela,
                     "grafico": resposta.grafico, "sugestoes": resposta.sugestoes, "fonte": resposta.fonte})
        st.rerun()


PAGINAS = {
    "Visão geral": (pagina_visao_geral, ":material/dashboard:"),
    "Equipamentos": (pagina_equipamentos, ":material/precision_manufacturing:"),
    "Manutenção preditiva": (pagina_preditiva, ":material/event_upcoming:"),
    "Confiabilidade": (pagina_confiabilidade, ":material/monitor_heart:"),
    "Custos": (pagina_custos, ":material/payments:"),
    "Modelo": (pagina_modelo, ":material/model_training:"),
    "Assistente": (pagina_assistente, ":material/forum:"),
}
