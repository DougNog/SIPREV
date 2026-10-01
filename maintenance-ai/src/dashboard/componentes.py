"""
src/dashboard/componentes.py
===============================
Peças de interface reutilizadas pelas páginas do dashboard.
"""

from __future__ import annotations

import html
import re

import pandas as pd
import streamlit as st

from src.assistant.formatacao import pct
from src.dashboard.theme import ORDEM_STATUS, STATUS_COLORS, STATUS_FUNDO, STATUS_ICONS


def cabecalho(titulo: str, subtitulo: str = "", referencia: str = "") -> None:
    st.markdown(
        f"<div class='mai-cabecalho'><div><h1>{html.escape(titulo)}</h1>"
        + (f"<p>{html.escape(subtitulo)}</p>" if subtitulo else "")
        + "</div>"
        + (f"<div class='mai-ref'>{referencia}</div>" if referencia else "")
        + "</div>",
        unsafe_allow_html=True,
    )


def faixa_kpis(itens: list[dict]) -> None:
    """itens: [{'rotulo', 'valor', 'nota'?, 'alerta'?}]"""
    blocos = []
    for it in itens:
        classe = "mai-kpi alerta" if it.get("alerta") else "mai-kpi"
        nota = f"<div class='nota'>{html.escape(it['nota'])}</div>" if it.get("nota") else ""
        blocos.append(f"<div class='{classe}'><div class='rotulo'>{html.escape(it['rotulo'])}</div>"
                      f"<div class='valor'>{html.escape(str(it['valor']))}</div>{nota}</div>")
    st.markdown(f"<div class='mai-faixa'>{''.join(blocos)}</div>", unsafe_allow_html=True)


def quadro_planta(visao: pd.DataFrame) -> None:
    """Quadro estilo andon: equipamentos agrupados por área, do maior
    para o menor risco; cada bloco abre a ficha do equipamento."""
    if len(visao) == 0:
        st.info("Nenhum equipamento com os filtros atuais.")
        return
    df = visao.copy()
    df["area"] = df["area"].fillna("Sem área")
    risco_area = df.groupby("area")["risco_falha"].max().sort_values(ascending=False)
    colunas = []
    for area in risco_area.index:
        tiles = []
        for r in df[df["area"] == area].sort_values("risco_falha", ascending=False).itertuples():
            status = r.classificacao_risco
            cor = STATUS_COLORS.get(status, "#8A99A6")
            fundo = STATUS_FUNDO.get(status, "#F4F6F8")
            icone = STATUS_ICONS.get(status, "")
            info = f"{icone} {status} · {r.tipo_equipamento} · crit. {str(r.criticidade).lower()}"
            tiles.append(
                f"<a class='mai-tile' href='?equip={html.escape(r.equipamento)}' target='_self' "
                f"style='border-left-color:{cor};background:{fundo}' "
                f"aria-label='{html.escape(r.equipamento)}: risco {r.risco_falha:.0f}%, {status}'>"
                f"<span class='risco' style='color:{cor}'>{r.risco_falha:.0f}%</span>"
                f"<span class='tag'>{html.escape(r.equipamento)}</span>"
                f"<div class='info'>{html.escape(info)}</div></a>"
            )
        colunas.append(f"<div class='mai-area'><h4>{html.escape(area)}</h4>{''.join(tiles)}</div>")
    st.markdown(f"<div class='mai-quadro'>{''.join(colunas)}</div>", unsafe_allow_html=True)


def legenda_status(contagem: dict | None = None) -> None:
    itens = []
    for s in ORDEM_STATUS:
        n = f" ({contagem.get(s, 0)})" if contagem is not None else ""
        itens.append(f"<span><b style='background:{STATUS_COLORS[s]}'></b>{s}{n}</span>")
    faixas = "Normal 0–30% · Atenção 30–60% · Alto risco 60–80% · Crítico 80–100%"
    st.markdown(f"<div class='mai-legenda'>{''.join(itens)}<span>{faixas}</span></div>", unsafe_allow_html=True)


def bloco_acao(texto_md: str, urgente: bool = False) -> None:
    classe = "mai-acao urgente" if urgente else "mai-acao"
    corpo = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(texto_md))
    st.markdown(f"<div class='{classe}'>{corpo}</div>", unsafe_allow_html=True)


def escapar_md(texto: str) -> str:
    """O Streamlit interpreta '$...$' como fórmula. Escapa o cifrão de 'R$'."""
    return (texto or "").replace("$", "\\$")


def status_texto(status: str) -> str:
    return f"{STATUS_ICONS.get(status, '')} {status}"


def tabela(df: pd.DataFrame, colunas_risco: tuple[str, ...] = ("Risco (%)",), altura: int | None = None) -> None:
    config = {}
    for c in df.columns:
        if c in colunas_risco:
            config[c] = st.column_config.ProgressColumn(c, format="%.0f%%", min_value=0, max_value=100)
        elif pd.api.types.is_float_dtype(df[c]):
            config[c] = st.column_config.NumberColumn(c, format="localized")
    kwargs = {"height": altura} if altura else {}
    st.dataframe(df, hide_index=True, width="stretch", column_config=config, **kwargs)


__all__ = ["cabecalho", "faixa_kpis", "quadro_planta", "legenda_status", "bloco_acao", "escapar_md",
           "status_texto", "tabela", "pct"]
