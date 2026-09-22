"""
src/dashboard/app.py
=======================
Dashboard administrativo do Maintenance AI, construído em Streamlit.

Executar com:
    streamlit run src/dashboard/app.py

O dashboard lê os dados diretamente do banco SQLite (data/maintenance_ai.db),
que é populado pelo pipeline (main.py). Se o banco ainda não existir, cada
página mostra uma mensagem orientando a rodar o pipeline primeiro.
"""

import sys
from pathlib import Path

# garante que a raiz do projeto está no path, mesmo quando o Streamlit
# executa este arquivo diretamente (não como módulo)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import json

import altair as alt
import pandas as pd
import streamlit as st

from config.settings import DATABASE_FILE, MODELS_DIR, RISK_THRESHOLDS
from src.dashboard.chatbot import EXEMPLOS_PERGUNTAS, gerar_relatorio_executivo, responder_pergunta
from src.dashboard.theme import CUSTOM_CSS, STATUS_COLORS, STATUS_ICONS, badge_html
from src.database.db import get_table_counts, read_table

st.set_page_config(page_title="Maintenance AI", page_icon="🛠", layout="wide")

PAGINAS_ICONES = {
    "Visão Executiva": "📊",
    "Saúde dos Equipamentos": "🩺",
    "Manutenção Preditiva": "🔮",
    "Confiabilidade": "⚙️",
    "Custos": "💰",
    "Modelo": "🧠",
    "Assistente": "💬",
}


def banco_disponivel() -> bool:
    return DATABASE_FILE.exists()


def carregar_dados():
    return {
        "equipamentos": read_table("equipamentos"),
        "historico": read_table("historico_manutencao"),
        "indicadores": read_table("indicadores"),
        "previsoes": read_table("previsoes"),
        "alertas": read_table("alertas"),
    }


def status_badge(classificacao: str) -> str:
    return badge_html(classificacao)


def grafico_ranking_risco(prev: pd.DataFrame):
    """Gráfico de risco por equipamento, colorido pelo status (mesma cor
    em todo o dashboard — nunca cor sozinha, o rótulo do eixo já mostra
    o nome do equipamento e o valor é escrito na barra)."""
    dados_grafico = prev[["equipamento", "risco_falha", "classificacao_risco"]].copy()
    ordem_status = list(STATUS_COLORS.keys())

    barras = (
        alt.Chart(dados_grafico)
        .mark_bar(cornerRadiusEnd=3, size=18)
        .encode(
            y=alt.Y("equipamento:N", sort=alt.EncodingSortField(field="risco_falha", order="descending"), title=None),
            x=alt.X("risco_falha:Q", title="Risco de falha (%)", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color(
                "classificacao_risco:N",
                title="Status",
                scale=alt.Scale(domain=ordem_status, range=[STATUS_COLORS[s] for s in ordem_status]),
            ),
            tooltip=[
                alt.Tooltip("equipamento:N", title="Equipamento"),
                alt.Tooltip("risco_falha:Q", title="Risco (%)", format=".0f"),
                alt.Tooltip("classificacao_risco:N", title="Status"),
            ],
        )
    )
    rotulos = barras.mark_text(align="left", dx=4, fontSize=12).encode(
        text=alt.Text("risco_falha:Q", format=".0f")
    )
    st.altair_chart((barras + rotulos).properties(height=32 * len(dados_grafico) + 40), width="stretch")


def pagina_visao_executiva(dados):
    st.header("Visão Executiva")

    ind = dados["indicadores"]
    if len(ind) == 0:
        st.info("Sem indicadores calculados ainda.")
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Equipamentos monitorados", len(dados["equipamentos"]))
    col2.metric("Disponibilidade média", f"{ind['disponibilidade_pct'].mean():.1f}%")
    col3.metric("MTBF médio (h)", f"{ind['mtbf_horas'].dropna().mean():,.0f}" if ind['mtbf_horas'].notna().any() else "N/D")
    col4.metric("MTTR médio (h)", f"{ind['mttr_horas'].dropna().mean():,.1f}" if ind['mttr_horas'].notna().any() else "N/D")

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("Total de falhas", int(ind["numero_falhas"].sum()))
    col6.metric("Custo de manutenção", f"R$ {ind['custo_total'].sum():,.0f}")
    col7.metric("Horas de parada (downtime)", f"{ind['downtime_total_horas'].sum():,.0f} h")
    corretiva_pct = ind["n_corretivas"].sum() / max(ind["n_corretivas"].sum() + ind["n_preventivas"].sum(), 1) * 100
    col8.metric("% Corretiva", f"{corretiva_pct:.0f}%", help="Percentual de manutenções corretivas em relação ao total (corretiva + preventiva)")

    st.subheader("Equipamentos críticos agora")
    prev = dados["previsoes"]
    criticos = prev[prev["classificacao_risco"].isin(["Crítico", "Alto risco"])].sort_values("risco_falha", ascending=False)
    if len(criticos) == 0:
        st.success("✅ Nenhum equipamento em risco alto ou crítico no momento.")
    else:
        tabela = criticos[["equipamento", "risco_falha", "classificacao_risco"]].copy()
        tabela["classificacao_risco"] = tabela["classificacao_risco"].apply(
            lambda c: f"{STATUS_ICONS.get(c, '')} {c}"
        )
        tabela = tabela.rename(columns={"equipamento": "Equipamento", "risco_falha": "Risco", "classificacao_risco": "Status"})
        st.dataframe(
            tabela,
            width="stretch", hide_index=True,
            column_config={
                "Risco": st.column_config.ProgressColumn("Risco", format="%.0f%%", min_value=0, max_value=100),
            },
        )

    st.subheader("Corretiva x Preventiva por equipamento")
    st.bar_chart(ind.set_index("equipamento")[["n_corretivas", "n_preventivas"]])


def pagina_saude_equipamentos(dados):
    st.header("Saúde dos Equipamentos")

    prev = dados["previsoes"].copy()
    hist = dados["historico"].copy()
    equip = dados["equipamentos"].copy()

    if len(prev) == 0:
        st.info("Sem previsões geradas ainda.")
        return

    ultimo_por_equip = hist.sort_values("data").groupby("equipamento").tail(1)

    tabela = (
        prev.merge(equip, on="equipamento", suffixes=("", "_eq"))
        .merge(
            ultimo_por_equip[["equipamento", "temperatura", "vibracao", "horas_operacao", "data"]],
            on="equipamento",
        )
    )

    col1, col2 = st.columns(2)
    areas = ["Todas"] + sorted(tabela["area"].unique().tolist())
    area_sel = col1.selectbox("Área", areas)
    niveis = ["Todos"] + sorted(tabela["classificacao_risco"].unique().tolist())
    nivel_sel = col2.selectbox("Status de risco", niveis)

    if area_sel != "Todas":
        tabela = tabela[tabela["area"] == area_sel]
    if nivel_sel != "Todos":
        tabela = tabela[tabela["classificacao_risco"] == nivel_sel]

    tabela["classificacao_risco"] = tabela["classificacao_risco"].apply(
        lambda c: f"{STATUS_ICONS.get(c, '')} {c}"
    )
    tabela = tabela.rename(columns={
        "equipamento": "Equipamento", "area": "Área", "criticidade": "Criticidade",
        "risco_falha": "Risco", "classificacao_risco": "Status",
        "temperatura": "Temperatura", "vibracao": "Vibração",
        "horas_operacao": "Horas Operação", "data": "Última Leitura",
    })
    colunas = ["Equipamento", "Área", "Criticidade", "Risco", "Status",
               "Temperatura", "Vibração", "Horas Operação", "Última Leitura"]
    st.dataframe(
        tabela[colunas].sort_values("Risco", ascending=False),
        width="stretch", hide_index=True,
        column_config={
            "Risco": st.column_config.ProgressColumn("Risco", format="%.0f%%", min_value=0, max_value=100),
        },
    )


def pagina_manutencao_preditiva(dados):
    st.header("Manutenção Preditiva")

    prev = dados["previsoes"].sort_values("risco_falha", ascending=False)
    if len(prev) == 0:
        st.info("Sem previsões geradas ainda.")
        return

    st.subheader("Ranking de risco")
    grafico_ranking_risco(prev)

    st.subheader("Detalhamento")
    for _, row in prev.iterrows():
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"**{row['equipamento']}** — {row['risco_falha']:.0f}%")
            c1.markdown(status_badge(row["classificacao_risco"]), unsafe_allow_html=True)
            c1.caption(f"Principais fatores: {row['principais_fatores']}")
            c2.metric("Risco", f"{row['risco_falha']:.0f}%")


def pagina_confiabilidade(dados):
    st.header("Confiabilidade")

    ind = dados["indicadores"]
    hist = dados["historico"]
    if len(ind) == 0:
        st.info("Sem indicadores calculados ainda.")
        return

    col1, col2 = st.columns(2)
    col1.metric("MTBF médio (h)", f"{ind['mtbf_horas'].dropna().mean():,.0f}" if ind['mtbf_horas'].notna().any() else "N/D")
    col2.metric("MTTR médio (h)", f"{ind['mttr_horas'].dropna().mean():,.1f}" if ind['mttr_horas'].notna().any() else "N/D")

    st.subheader("Pareto de falhas por equipamento")
    pareto = ind[["equipamento", "numero_falhas"]].sort_values("numero_falhas", ascending=False)
    st.bar_chart(pareto.set_index("equipamento"))

    st.subheader("Componentes com mais falhas")
    falhas = hist[hist["falhou"] == 1]
    if len(falhas) > 0:
        comp = falhas["componente"].value_counts().reset_index()
        comp.columns = ["Componente", "Falhas"]
        st.bar_chart(comp.set_index("Componente"))
    else:
        st.info("Nenhuma falha registrada.")

    st.subheader("Disponibilidade por equipamento")
    st.bar_chart(ind.set_index("equipamento")["disponibilidade_pct"])


def pagina_custos(dados):
    st.header("Custos")

    ind = dados["indicadores"]
    hist = dados["historico"]
    if len(ind) == 0:
        st.info("Sem indicadores calculados ainda.")
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Custo total", f"R$ {ind['custo_total'].sum():,.0f}")
    col2.metric("Custo corretiva", f"R$ {ind['custo_corretiva'].sum():,.0f}")
    col3.metric("Custo preventiva", f"R$ {ind['custo_preventiva'].sum():,.0f}")

    st.subheader("Custo total por equipamento")
    st.bar_chart(ind.set_index("equipamento")["custo_total"])

    st.subheader("Custo por área")
    custo_area = hist.merge(dados["equipamentos"][["equipamento", "area"]], on="equipamento")
    custo_area = custo_area.groupby("area")["custo_manutencao"].sum().sort_values(ascending=False)
    st.bar_chart(custo_area)


def pagina_modelo(dados):
    st.header("Modelo de Machine Learning")

    modelos_meta = sorted(MODELS_DIR.glob("modelo_falha_v*_metadata.json"))
    if not modelos_meta:
        st.info("Nenhum modelo treinado ainda.")
        return

    with open(modelos_meta[-1], encoding="utf-8") as f:
        meta = json.load(f)

    col1, col2, col3 = st.columns(3)
    col1.metric("Algoritmo", meta["algoritmo"])
    col2.metric("Versão", meta["versao"])
    col3.metric("Treinado em", meta["data_treinamento"][:10])

    m = meta["metricas"]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Precision", f"{m['precision']:.3f}")
    col2.metric("Recall (falha)", f"{m['recall']:.3f}")
    col3.metric("F1-score", f"{m['f1_score']:.3f}")
    col4.metric("ROC-AUC", f"{m['roc_auc']:.3f}" if m.get("roc_auc") else "N/D")

    st.subheader("Matriz de confusão")
    cm_path = Path(__file__).resolve().parent.parent.parent / "reports" / "figures" / f"matriz_confusao_{meta['algoritmo'].lower().replace(' ', '_')}.png"
    if cm_path.exists():
        st.image(str(cm_path), width=400)

    st.subheader("Importância das variáveis (feature importance)")
    fi_path = Path(__file__).resolve().parent.parent.parent / "reports" / "figures" / "feature_importance.png"
    if fi_path.exists():
        st.image(str(fi_path), width=600)

    st.subheader("Features usadas")
    st.write(", ".join(meta["features"]))


def pagina_assistente(dados):
    st.header("Assistente de Manutenção")
    st.caption(
        "Assistente baseado em regras (não é uma IA generativa) — responde perguntas "
        "sobre os dados já calculados pelo pipeline: risco, KPIs, alertas e agendamento."
    )

    with st.expander("Exemplos de perguntas que posso responder"):
        for exemplo in EXEMPLOS_PERGUNTAS:
            st.markdown(f"- {exemplo}")

    relatorio = gerar_relatorio_executivo(dados)
    st.download_button(
        "📄 Baixar relatório executivo (.txt)",
        data=relatorio,
        file_name=f"relatorio_maintenance_ai_{pd.Timestamp.now().strftime('%Y%m%d_%H%M')}.txt",
        mime="text/plain",
    )

    if "chat_historico" not in st.session_state:
        st.session_state.chat_historico = [
            {"role": "assistant", "content": "Olá! Pergunte sobre risco de equipamentos, quando agendar manutenção, KPIs ou peça um relatório."}
        ]

    for msg in st.session_state.chat_historico:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    pergunta = st.chat_input("Digite sua pergunta...")
    if pergunta:
        st.session_state.chat_historico.append({"role": "user", "content": pergunta})
        resposta = responder_pergunta(pergunta, dados)
        st.session_state.chat_historico.append({"role": "assistant", "content": resposta})
        st.rerun()


def main():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    st.sidebar.title("🛠 Maintenance AI")
    st.sidebar.caption("Plataforma de Inteligência de Manutenção")

    if not banco_disponivel():
        st.warning(
            "Banco de dados ainda não encontrado. Rode o pipeline completo primeiro:\n\n"
            "```powershell\npython main.py\n```"
        )
        st.stop()

    dados = carregar_dados()

    paginas = {
        "Visão Executiva": pagina_visao_executiva,
        "Saúde dos Equipamentos": pagina_saude_equipamentos,
        "Manutenção Preditiva": pagina_manutencao_preditiva,
        "Confiabilidade": pagina_confiabilidade,
        "Custos": pagina_custos,
        "Modelo": pagina_modelo,
        "Assistente": pagina_assistente,
    }

    st.sidebar.divider()
    opcoes_com_icone = [f"{PAGINAS_ICONES[nome]}  {nome}" for nome in paginas]
    escolha = st.sidebar.radio("Navegação", opcoes_com_icone, label_visibility="collapsed")
    pagina = escolha.split("  ", 1)[1]

    if len(dados["previsoes"]) > 0:
        n_criticos = (dados["previsoes"]["classificacao_risco"] == "Crítico").sum()
        n_alto = (dados["previsoes"]["classificacao_risco"] == "Alto risco").sum()
        st.sidebar.divider()
        if n_criticos > 0:
            st.sidebar.error(f"🔴 {n_criticos} equipamento(s) em risco crítico")
        if n_alto > 0:
            st.sidebar.warning(f"🔶 {n_alto} equipamento(s) em alto risco")

    paginas[pagina](dados)


if __name__ == "__main__":
    main()
