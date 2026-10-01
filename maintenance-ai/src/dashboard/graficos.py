"""
src/dashboard/graficos.py
============================
Gráficos Plotly do dashboard (todos com o tema de src/dashboard/theme.py).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src.assistant.resposta import Grafico
from src.dashboard.theme import (
    AZUL_CLARO,
    AZUL_PROCESSO,
    COR_CORRETIVA,
    COR_PREVENTIVA,
    LINHA,
    ORDEM_STATUS,
    STATUS_COLORS,
    TINTA_2,
)

CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}


def _altura(n: int, por_item: int = 30, minimo: int = 220) -> int:
    return max(minimo, 70 + por_item * n)


def ranking_risco(prev: pd.DataFrame, titulo: str = "Risco de falha por equipamento") -> go.Figure:
    df = prev.sort_values("risco_falha")
    fig = go.Figure(go.Bar(
        x=df["risco_falha"], y=df["equipamento"], orientation="h",
        marker_color=[STATUS_COLORS.get(s, TINTA_2) for s in df["classificacao_risco"]],
        text=[f"{v:.0f}%" for v in df["risco_falha"]], textposition="outside",
        customdata=df["classificacao_risco"],
        hovertemplate="<b>%{y}</b><br>Risco: %{x:.0f}%<br>%{customdata}<extra></extra>",
    ))
    for limite in (30, 60, 80):
        fig.add_vline(x=limite, line_width=1, line_dash="dot", line_color=LINHA)
    fig.update_layout(title=titulo, height=_altura(len(df)), xaxis=dict(range=[0, 105], title="Risco (%)"),
                      yaxis=dict(title=None), showlegend=False)
    return fig


def matriz_risco_criticidade(visao: pd.DataFrame) -> go.Figure:
    """Risco (eixo x) × criticidade operacional (eixo y): o canto
    superior direito é onde a prioridade é máxima."""
    ordem = {"Baixa": 1, "Média": 2, "Alta": 3}
    df = visao.dropna(subset=["risco_falha", "criticidade"]).copy()
    df["y"] = df["criticidade"].map(ordem)
    # leve deslocamento vertical para tags com mesma criticidade não se sobreporem
    df["y"] = df["y"] + df.groupby("criticidade").cumcount().map(lambda i: ((i % 3) - 1) * 0.12)
    fig = go.Figure()
    fig.add_shape(type="rect", x0=60, x1=105, y0=2.5, y1=3.5, fillcolor="#FBE3E3", line_width=0, layer="below")
    fig.add_annotation(x=104, y=3.45, text="Prioridade máxima", showarrow=False, xanchor="right",
                       font=dict(color=STATUS_COLORS["Crítico"], size=12))
    fig.add_trace(go.Scatter(
        x=df["risco_falha"], y=df["y"], mode="markers+text", text=df["equipamento"], textposition="top center",
        marker=dict(size=16, color=[STATUS_COLORS.get(s, TINTA_2) for s in df["classificacao_risco"]],
                    line=dict(color="white", width=1.5)),
        customdata=df[["criticidade", "classificacao_risco"]],
        hovertemplate="<b>%{text}</b><br>Risco: %{x:.0f}%<br>Criticidade: %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
    ))
    fig.update_layout(title="Risco × criticidade operacional", height=380, showlegend=False,
                      xaxis=dict(range=[0, 105], title="Risco de falha (%)"),
                      yaxis=dict(tickvals=[1, 2, 3], ticktext=["Baixa", "Média", "Alta"], range=[0.5, 3.6],
                                 title="Criticidade"))
    return fig


def falhas_por_mes(hist: pd.DataFrame, meses: int = 24) -> go.Figure:
    df = hist.dropna(subset=["data"]).copy()
    df["mes"] = df["data"].dt.to_period("M").dt.to_timestamp()
    serie = df.groupby("mes").agg(falhas=("falhou", "sum"), custo=("custo_manutencao", "sum")).reset_index().tail(meses)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=serie["mes"], y=serie["falhas"], name="Falhas", marker_color=AZUL_CLARO,
                         hovertemplate="%{x|%m/%Y}: %{y} falhas<extra></extra>"))
    media = serie["falhas"].rolling(3, min_periods=1).mean()
    fig.add_trace(go.Scatter(x=serie["mes"], y=media, name="Média móvel (3 meses)", mode="lines",
                             line=dict(color=AZUL_PROCESSO, width=2.5),
                             hovertemplate="%{x|%m/%Y}: média %{y:.1f}<extra></extra>"))
    fig.update_layout(title=f"Falhas por mês (últimos {meses} meses)", height=330, yaxis_title=None, xaxis_title=None,
                      bargap=0.25)
    return fig


def custo_mensal_por_tipo(hist: pd.DataFrame, meses: int = 24) -> go.Figure:
    df = hist.dropna(subset=["data"]).copy()
    df["mes"] = df["data"].dt.to_period("M").dt.to_timestamp()
    tabela = df.pivot_table(index="mes", columns="tipo_manutencao", values="custo_manutencao", aggfunc="sum").fillna(0).tail(meses)
    fig = go.Figure()
    for tipo, cor in [("Preventiva", COR_PREVENTIVA), ("Corretiva", COR_CORRETIVA)]:
        if tipo in tabela.columns:
            fig.add_trace(go.Bar(x=tabela.index, y=tabela[tipo], name=tipo, marker_color=cor,
                                 hovertemplate="%{x|%m/%Y}: R$ %{y:,.0f}<extra>" + tipo + "</extra>"))
    fig.update_layout(barmode="stack", title=f"Custo mensal por tipo de manutenção (últimos {meses} meses)",
                      height=340, yaxis=dict(tickprefix="R$ ", tickformat=",.0f"))
    return fig


def custo_por_equipamento(ind: pd.DataFrame) -> go.Figure:
    df = ind.sort_values("custo_total")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=df["equipamento"], x=df["custo_preventiva"], name="Preventiva", orientation="h",
                         marker_color=COR_PREVENTIVA, hovertemplate="%{y}: R$ %{x:,.0f}<extra>Preventiva</extra>"))
    fig.add_trace(go.Bar(y=df["equipamento"], x=df["custo_corretiva"], name="Corretiva", orientation="h",
                         marker_color=COR_CORRETIVA, hovertemplate="%{y}: R$ %{x:,.0f}<extra>Corretiva</extra>"))
    fig.update_layout(barmode="stack", title="Custo por equipamento: corretiva × preventiva",
                      height=_altura(len(df)), xaxis=dict(tickprefix="R$ ", tickformat=",.0f"))
    return fig


def barras_simples(df: pd.DataFrame, x: str, y: str, titulo: str, horizontal: bool = False,
                   formato: str = ",.0f", prefixo: str = "", sufixo: str = "", cor: str = AZUL_PROCESSO) -> go.Figure:
    if horizontal:
        df = df.sort_values(y)
        fig = go.Figure(go.Bar(x=df[y], y=df[x].astype(str), orientation="h", marker_color=cor,
                               hovertemplate=f"%{{y}}: {prefixo}%{{x:{formato}}}{sufixo}<extra></extra>"))
        fig.update_layout(height=_altura(len(df)), xaxis=dict(tickprefix=prefixo, ticksuffix=sufixo))
    else:
        fig = go.Figure(go.Bar(x=df[x].astype(str), y=df[y], marker_color=cor,
                               hovertemplate=f"%{{x}}: {prefixo}%{{y:{formato}}}{sufixo}<extra></extra>"))
        fig.update_layout(height=330, yaxis=dict(tickprefix=prefixo, ticksuffix=sufixo))
    fig.update_layout(title=titulo, showlegend=False)
    return fig


def pareto_falhas(ind: pd.DataFrame) -> go.Figure:
    df = ind[["equipamento", "numero_falhas"]].sort_values("numero_falhas", ascending=False)
    total = df["numero_falhas"].sum() or 1
    acumulado = df["numero_falhas"].cumsum() / total * 100
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df["equipamento"], y=df["numero_falhas"], name="Falhas", marker_color=AZUL_PROCESSO,
                         hovertemplate="%{x}: %{y} falhas<extra></extra>"))
    fig.add_trace(go.Scatter(x=df["equipamento"], y=acumulado, name="% acumulado", yaxis="y2", mode="lines+markers",
                             line=dict(color=COR_CORRETIVA, width=2), hovertemplate="%{x}: %{y:.0f}% acumulado<extra></extra>"))
    fig.add_hline(y=80, line_dash="dot", line_color=LINHA, yref="y2")
    fig.update_layout(title="Pareto de falhas por equipamento", height=360,
                      yaxis2=dict(overlaying="y", side="right", range=[0, 105], tickvals=[0, 25, 50, 80, 100], ticksuffix="%", showgrid=False))
    return fig


def mtbf_mttr(ind: pd.DataFrame, visao: pd.DataFrame | None = None) -> go.Figure:
    df = ind.dropna(subset=["mtbf_horas", "mttr_horas"]).copy()
    if visao is not None and "classificacao_risco" in visao.columns:
        df = df.merge(visao[["equipamento", "classificacao_risco"]], on="equipamento", how="left")
    cores = [STATUS_COLORS.get(s, AZUL_PROCESSO) for s in df.get("classificacao_risco", [])] or AZUL_PROCESSO
    fig = go.Figure(go.Scatter(
        x=df["mtbf_horas"], y=df["mttr_horas"], mode="markers+text", text=df["equipamento"], textposition="top center",
        marker=dict(size=14, color=cores, line=dict(color="white", width=1.5)),
        hovertemplate="<b>%{text}</b><br>MTBF: %{x:,.0f} h<br>MTTR: %{y:.1f} h<extra></extra>",
    ))
    fig.add_vline(x=df["mtbf_horas"].median(), line_dash="dot", line_color=LINHA)
    fig.add_hline(y=df["mttr_horas"].median(), line_dash="dot", line_color=LINHA)
    fig.add_annotation(x=0.99, y=0.02, xref="paper", yref="paper", text="Canto superior esquerdo: quebra muito e demora a voltar",
                       showarrow=False, xanchor="right", yanchor="bottom", font=dict(color=TINTA_2, size=11))
    fig.update_layout(title="MTBF × MTTR (linhas = medianas)", height=380, showlegend=False,
                      xaxis=dict(title="MTBF (h) — maior é melhor", tickformat=",.0f"),
                      yaxis=dict(title="MTTR (h) — menor é melhor"))
    return fig


def medidor_risco(valor: float, classificacao: str) -> go.Figure:
    cor = STATUS_COLORS.get(classificacao, AZUL_PROCESSO)
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=valor, number=dict(suffix="%", font=dict(size=44, color=cor)),
        gauge=dict(
            axis=dict(range=[0, 100], tickvals=[0, 30, 60, 80, 100], tickcolor=TINTA_2),
            bar=dict(color=cor, thickness=0.28),
            bgcolor="white", borderwidth=0,
            steps=[dict(range=[0, 30], color="#F1F3F5"), dict(range=[30, 60], color="#FFF6DB"),
                   dict(range=[60, 80], color="#FDE9DD"), dict(range=[80, 100], color="#FBE3E3")],
        ),
    ))
    fig.update_layout(height=230, margin=dict(l=36, r=36, t=24, b=4))
    return fig


def tendencia_sensores(hist_equip: pd.DataFrame, variaveis: list[str], nomes: dict[str, str]) -> go.Figure:
    """Pequenos múltiplos: uma faixa por sensor (média semanal), com as
    falhas marcadas como linhas verticais."""
    from plotly.subplots import make_subplots

    df = hist_equip.dropna(subset=["data"]).sort_values("data")
    semanal = df.set_index("data")[variaveis].resample("W").mean().dropna(how="all")
    falhas = df[df["falhou"] == 1]["data"] if "falhou" in df.columns else pd.Series(dtype="datetime64[ns]")
    fig = make_subplots(rows=len(variaveis), cols=1, shared_xaxes=True, vertical_spacing=0.07,
                        subplot_titles=[nomes.get(v, v) for v in variaveis])
    for i, v in enumerate(variaveis, 1):
        fig.add_trace(go.Scatter(x=semanal.index, y=semanal[v], mode="lines", line=dict(color=AZUL_PROCESSO, width=1.6),
                                 name=nomes.get(v, v), hovertemplate="%{x|%d/%m/%Y}: %{y:.2f}<extra>" + nomes.get(v, v) + "</extra>"),
                      row=i, col=1)
        if len(falhas):
            base_y = semanal[v].min() if semanal[v].notna().any() else 0
            fig.add_trace(go.Scatter(x=falhas, y=[base_y] * len(falhas), mode="markers", name="Falha",
                                     marker=dict(symbol="triangle-up", size=7, color=STATUS_COLORS["Crítico"]),
                                     hovertemplate="Falha em %{x|%d/%m/%Y}<extra></extra>"), row=i, col=1)
    fig.update_layout(height=150 * len(variaveis) + 60, showlegend=False,
                      title="Sensores (média semanal); triângulos vermelhos = falhas")
    for anotacao in fig.layout.annotations:
        anotacao.font = dict(size=13, color=TINTA_2)
        anotacao.x = 0
        anotacao.xanchor = "left"
    return fig


def matriz_confusao(vp: int, fp: int, vn: int, fn: int) -> go.Figure:
    z = [[vn, fp], [fn, vp]]
    texto = [[f"{vn}<br>acertos (sem falha)", f"{fp}<br>alarmes falsos"],
             [f"{fn}<br>falhas não detectadas", f"{vp}<br>falhas detectadas"]]
    fig = go.Figure(go.Heatmap(z=z, x=["Previsto: sem falha", "Previsto: falha"], y=["Real: sem falha", "Real: falha"],
                               text=texto, texttemplate="%{text}", colorscale=[[0, "#F4F6F8"], [1, AZUL_CLARO]],
                               showscale=False, hoverinfo="skip"))
    fig.update_layout(title="Matriz de confusão (base de teste)", height=320, yaxis=dict(autorange="reversed"))
    return fig


def importancia_variaveis(importancias: dict[str, float], nomes: dict[str, str]) -> go.Figure:
    df = pd.DataFrame({"variavel": [nomes.get(k, k) for k in importancias], "importancia": list(importancias.values())})
    return barras_simples(df, "variavel", "importancia", "Importância das variáveis no modelo", horizontal=True,
                          formato=".3f")


def de_especificacao(g: Grafico) -> go.Figure | None:
    """Desenha o gráfico pedido pelo assistente."""
    df = g.dados
    if df is None or len(df) == 0 or g.x not in df.columns or g.y not in df.columns:
        return None
    prefixo = "R$ " if g.unidade == "R$" else ""
    sufixo = "%" if g.unidade == "%" else ""
    if g.tipo == "linha":
        fig = go.Figure(go.Scatter(x=df[g.x], y=df[g.y], mode="lines+markers", line=dict(color=AZUL_PROCESSO, width=2),
                                   marker=dict(size=5)))
        fig.update_layout(title=g.titulo, height=300, yaxis=dict(tickprefix=prefixo, ticksuffix=sufixo))
        return fig
    cores = AZUL_PROCESSO
    if g.cor and g.cor in df.columns:
        cores = [STATUS_COLORS.get(v, AZUL_PROCESSO) for v in df[g.cor]]
    if g.tipo == "barra_h":
        d = df.iloc[::-1]
        if isinstance(cores, list):
            cores = cores[::-1]
        fig = go.Figure(go.Bar(x=d[g.y], y=d[g.x].astype(str), orientation="h", marker_color=cores,
                               hovertemplate=f"%{{y}}: {prefixo}%{{x:,.1f}}{sufixo}<extra></extra>"))
        eixo = dict(tickprefix=prefixo, ticksuffix=sufixo)
        if g.unidade == "%":
            eixo["range"] = [0, 100]
        fig.update_layout(title=g.titulo, height=_altura(len(d), 28, 200), xaxis=eixo, margin=dict(b=24))
        return fig
    fig = go.Figure(go.Bar(x=df[g.x].astype(str), y=df[g.y], marker_color=cores,
                           hovertemplate=f"%{{x}}: {prefixo}%{{y:,.1f}}{sufixo}<extra></extra>"))
    fig.update_layout(title=g.titulo, height=300, yaxis=dict(tickprefix=prefixo, ticksuffix=sufixo))
    return fig


__all__ = [n for n in dir() if not n.startswith("_")] + ["ORDEM_STATUS"]
