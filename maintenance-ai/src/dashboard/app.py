"""
src/dashboard/app.py
=======================
Dashboard do Maintenance AI (Streamlit).

Executar com:
    streamlit run src/dashboard/app.py

Lê os dados do banco SQLite (data/maintenance_ai.db), populado pelo
pipeline (python main.py). As páginas ficam em src/dashboard/paginas.py,
os gráficos em graficos.py e a identidade visual em theme.py.
"""

import sys
from pathlib import Path

# garante que a raiz do projeto está no path quando o Streamlit executa
# este arquivo diretamente
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import json

import pandas as pd
import streamlit as st

from config.settings import DATABASE_FILE, MODELS_DIR
from src.assistant import BaseConhecimento
from src.dashboard.paginas import PAGINAS
from src.dashboard.theme import CUSTOM_CSS, STATUS_COLORS
from src.database.db import read_table

st.set_page_config(page_title="Maintenance AI", page_icon=":material/precision_manufacturing:", layout="wide")

TABELAS = {"equipamentos": "equipamentos", "historico": "historico_manutencao", "indicadores": "indicadores",
           "previsoes": "previsoes", "alertas": "alertas"}


@st.cache_data(show_spinner=False)
def carregar_dados(_assinatura: float) -> dict:
    """_assinatura = data de modificação do banco: quando o pipeline roda
    de novo, o cache é invalidado automaticamente."""
    dados = {}
    for chave, tabela in TABELAS.items():
        try:
            dados[chave] = read_table(tabela)
        except Exception:
            dados[chave] = pd.DataFrame()
    return dados


def carregar_metadados_modelo() -> dict | None:
    arquivos = list(MODELS_DIR.glob("modelo_falha_v*_metadata.json"))
    if not arquivos:
        return None

    def versao(p: Path) -> int:
        try:
            return int(p.stem.replace("modelo_falha_v", "").replace("_metadata", ""))
        except ValueError:
            return -1

    with open(max(arquivos, key=versao), encoding="utf-8") as f:
        return json.load(f)


def filtrar(dados: dict, tags: list[str]) -> dict:
    return {k: (df[df["equipamento"].isin(tags)] if len(df) and "equipamento" in df.columns else df)
            for k, df in dados.items()}


def barra_lateral(dados: dict) -> tuple[str, dict]:
    sb = st.sidebar
    sb.markdown("<div class='mai-marca'>Maintenance AI</div>"
                "<div class='mai-marca-sub'>Inteligência de manutenção</div>", unsafe_allow_html=True)

    nomes = list(PAGINAS.keys())
    if st.session_state.get("pagina_destino") in nomes:
        st.session_state["pagina"] = st.session_state.pop("pagina_destino")
    if "pagina" not in st.session_state or st.session_state["pagina"] not in nomes:
        st.session_state["pagina"] = nomes[0]
    pagina = sb.radio("Navegação", nomes, key="pagina", label_visibility="collapsed",
                      format_func=lambda n: n)

    equip = dados["equipamentos"]
    filtros = {}
    if len(equip):
        sb.divider()
        sb.markdown("**Filtros**")
        for coluna, rotulo in [("area", "Área"), ("tipo_equipamento", "Tipo"), ("criticidade", "Criticidade")]:
            if coluna in equip.columns:
                opcoes = sorted(equip[coluna].dropna().unique().tolist())
                escolha = sb.multiselect(rotulo, opcoes, key=f"filtro_{coluna}", placeholder="Todas")
                if escolha:
                    filtros[coluna] = escolha

    prev = dados["previsoes"]
    if len(prev):
        sb.divider()
        for status in ("Crítico", "Alto risco"):
            tags = prev[prev["classificacao_risco"] == status].sort_values("risco_falha", ascending=False)["equipamento"]
            if len(tags):
                sb.markdown(f"<div class='mai-alerta-lateral' style='border-left-color:{STATUS_COLORS[status]}'>"
                            f"<b>{status}</b>: {', '.join(tags)}</div>", unsafe_allow_html=True)
    return pagina, filtros


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    if not DATABASE_FILE.exists():
        st.sidebar.markdown("<div class='mai-marca'>Maintenance AI</div>", unsafe_allow_html=True)
        st.warning("Banco de dados não encontrado. Rode o pipeline primeiro:\n\n```powershell\npython main.py\n```")
        st.stop()

    # link do quadro da planta (?equip=TAG) abre a ficha do equipamento
    equip_param = st.query_params.get("equip")
    if equip_param:
        st.session_state["pagina_destino"] = "Equipamentos"
        st.session_state["equip_sel"] = equip_param
        st.query_params.clear()

    assinatura = DATABASE_FILE.stat().st_mtime
    dados_full = carregar_dados(assinatura)
    pagina, filtros = barra_lateral(dados_full)

    equip = dados_full["equipamentos"]
    tags = equip["equipamento"].tolist()
    for coluna, valores in filtros.items():
        tags = equip[equip["equipamento"].isin(tags) & equip[coluna].isin(valores)]["equipamento"].tolist()
    dados = filtrar(dados_full, tags) if filtros else dados_full

    base = BaseConhecimento(dados)
    meta = carregar_metadados_modelo()
    data_ref = base.data_mais_recente()
    ref = []
    if data_ref is not None and not pd.isna(data_ref):
        ref.append(f"Dados até {data_ref:%d/%m/%Y}")
    if meta:
        ref.append(f"modelo {meta['algoritmo']} {meta['versao']}")
    if filtros:
        ref.append("<b>filtros ativos</b>")

    ctx = {"dados": dados, "dados_full": dados_full, "base": base, "meta": meta, "ref": " · ".join(ref),
           "assinatura_dados": assinatura}
    PAGINAS[pagina][0](ctx)


if __name__ == "__main__":
    main()
