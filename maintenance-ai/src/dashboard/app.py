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

import html
import re
import sys
import unicodedata
from pathlib import Path

# garante que a raiz do projeto está no path quando o Streamlit executa
# este arquivo diretamente
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))


import pandas as pd
import streamlit as st

from config.settings import DATABASE_FILE
from src.assistant import BaseConhecimento
from src.dashboard.componentes import link_ficha, nova_execucao
from src.dashboard.paginas import PAGINAS
from src.dashboard.theme import CUSTOM_CSS, cor_status
from src.database.db import read_table
from src.prediction.predict_risk import metadados_modelo_em_uso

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
    """Metadados do modelo que gerou as previsões (o .pkl mais recente desta
    máquina) — e não simplesmente o _metadata.json mais novo da pasta."""
    return metadados_modelo_em_uso()


def data_referencia(dados_full: dict) -> pd.Timestamp | None:
    """Data mais recente do histórico, SEM filtro: não muda ao filtrar."""
    hist = dados_full.get("historico", pd.DataFrame())
    if len(hist) == 0 or "data" not in hist.columns:
        return None
    return pd.to_datetime(hist["data"], errors="coerce").max()


def bloco_precisa_de_acao(base: BaseConhecimento, filtrado: bool) -> None:
    """Barra lateral: equipamentos em Crítico/Alto risco na ordem ÚNICA de prioridade."""
    criticos = base.criticos()
    sb = st.sidebar
    sb.divider()
    sb.markdown("<div class='mai-secao-lateral'>Precisa de ação" + (" · no filtro" if filtrado else "") + "</div>",
                unsafe_allow_html=True)
    if len(criticos) == 0:
        sb.caption("Nenhum equipamento em Alto risco ou Crítico.")
        return
    linhas = []
    for r in criticos.itertuples():
        linhas.append(f"<a class='mai-alerta-lateral' href='{link_ficha(r.equipamento)}' target='_self' "
                      f"title='Abrir a ficha do {html.escape(r.equipamento)}'>"
                      f"<i style='background:{cor_status(r.classificacao_risco)}'></i>"
                      f"<b>{html.escape(r.equipamento)}</b><span>{html.escape(r.classificacao_risco)}</span>"
                      f"<span class='prazo'>{html.escape(r.prazo)}</span></a>")
    sb.markdown("".join(linhas), unsafe_allow_html=True)


def filtrar(dados: dict, tags: list[str]) -> dict:
    return {k: (df[df["equipamento"].isin(tags)] if len(df) and "equipamento" in df.columns else df)
            for k, df in dados.items()}


FILTROS = [("area", "Área"), ("tipo_equipamento", "Tipo"), ("criticidade", "Criticidade")]


def _limpar_filtros() -> None:
    for coluna, _ in FILTROS:
        st.session_state[f"filtro_{coluna}"] = []


def criar_paginas(ctx: dict) -> dict:
    """Uma st.Page por página do painel. Cada página recebe o mesmo `ctx`
    (preenchido mais abaixo no main, antes de a página rodar)."""
    paginas = {}
    for i, (nome, (funcao, icone)) in enumerate(PAGINAS.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", nome.lower())
                      .encode("ascii", "ignore").decode()).strip("-")
        paginas[nome] = st.Page(lambda f=funcao: f(ctx), title=nome, icon=icone, url_path=slug, default=(i == 0))
    return paginas


def menu_lateral(paginas: dict, atual: str) -> None:
    """Marca + links das páginas. O link da página aberta ganha a classe
    "-ativo" (pela key do container) para o CSS destacá-lo."""
    sb = st.sidebar
    sb.markdown("<div class='mai-marca'>Maintenance AI</div>"
                "<div class='mai-marca-sub'>Inteligência de manutenção</div>", unsafe_allow_html=True)
    menu = sb.container(key="mai-nav")
    for nome, pagina in paginas.items():
        chave = f"mai-nav-{pagina.url_path or 'inicio'}" + ("-ativo" if nome == atual else "")
        menu.container(key=chave).page_link(pagina, label=nome, icon=pagina.icon)


def filtros_laterais(equip: pd.DataFrame) -> dict:
    sb = st.sidebar
    filtros = {}
    if len(equip) == 0:
        return filtros
    sb.divider()
    sb.markdown("<div class='mai-secao-lateral'>Filtros</div>", unsafe_allow_html=True)
    for coluna, rotulo in FILTROS:
        if coluna in equip.columns:
            opcoes = sorted(equip[coluna].dropna().unique().tolist())
            escolha = sb.multiselect(rotulo, opcoes, key=f"filtro_{coluna}", placeholder="Todas")
            # escolher todas as opções é o mesmo que não filtrar
            if escolha and set(escolha) != set(opcoes):
                filtros[coluna] = escolha
    if filtros:
        sb.button("Limpar filtros", icon=":material/filter_alt_off:", on_click=_limpar_filtros, width="stretch")
    return filtros


def main() -> None:
    nova_execucao()
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    if not DATABASE_FILE.exists():
        st.sidebar.markdown("<div class='mai-marca'>Maintenance AI</div>", unsafe_allow_html=True)
        st.warning("Banco de dados não encontrado. Rode o pipeline primeiro:\n\n```powershell\npython main.py\n```")
        st.stop()

    ctx: dict = {}
    paginas = criar_paginas(ctx)
    navegacao = st.navigation(list(paginas.values()), position="hidden")

    # link do quadro da planta (?equip=TAG) abre a ficha do equipamento
    equip_param = st.query_params.get("equip")
    if equip_param:
        st.session_state["equip_sel"] = equip_param
        st.query_params.clear()
        if navegacao.title != "Equipamentos":
            st.session_state["pagina_destino"] = "Equipamentos"
    # outra parte do painel pediu para abrir uma página (ex.: botão "Perguntar ao assistente")
    destino = st.session_state.pop("pagina_destino", None)
    if destino in paginas and destino != navegacao.title:
        st.switch_page(paginas[destino])

    menu_lateral(paginas, navegacao.title)
    assinatura = DATABASE_FILE.stat().st_mtime
    dados_full = carregar_dados(assinatura)
    equip = dados_full["equipamentos"]
    filtros = filtros_laterais(equip)

    tags = equip["equipamento"].tolist()
    for coluna, valores in filtros.items():
        tags = equip[equip["equipamento"].isin(tags) & equip[coluna].isin(valores)]["equipamento"].tolist()
    dados = filtrar(dados_full, tags) if filtros else dados_full

    base = BaseConhecimento(dados)
    bloco_precisa_de_acao(base, filtrado=bool(filtros))
    meta = carregar_metadados_modelo()
    data_ref = data_referencia(dados_full)
    # chips do cabeçalho; o de filtros fica sempre no lugar (invisível
    # quando não há filtro) para o cabeçalho não mudar de tamanho
    chips = []
    if data_ref is not None and not pd.isna(data_ref):
        chips.append({"texto": f"Dados até {data_ref:%d/%m/%Y}", "dica": "Data do registro mais recente (não muda com os filtros)"})
    if meta:
        chips.append({"texto": f"Modelo {meta['algoritmo']} {meta['versao']}"})
    chips.append({"texto": "Filtros ativos", "ativo": True, "reservado": not filtros})

    ctx.update({"dados": dados, "dados_full": dados_full, "base": base, "meta": meta, "chips": chips,
                "data_ref": data_ref, "filtros": filtros, "assinatura_dados": assinatura, "paginas": paginas,
                "ir_para": lambda nome: st.switch_page(paginas[nome])})
    navegacao.run()


if __name__ == "__main__":
    main()
