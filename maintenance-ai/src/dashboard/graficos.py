"""
src/dashboard/graficos.py
============================
Gráficos Plotly do dashboard (todos com o tema de src/dashboard/theme.py).
"""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go

from src.assistant.formatacao import num
from src.assistant.resposta import Grafico
from src.dashboard.theme import (
    AZUL_CLARO,
    BORDA,
    CONFIG_PLOTLY,
    COR_CORRETIVA,
    FONTE_TITULO,
    LIMITES_RISCO,
    ORDEM_STATUS,
    PRIMARIA,
    STATUS_COLORS,
    STATUS_FUNDO,
    SUPERFICIE,
    TEXTO,
    TEXTO_2,
    cor_tipo_manutencao,
)

CONFIG = CONFIG_PLOTLY
AZUL_PROCESSO = PRIMARIA  # nome antigo
LINHA = BORDA             # nome antigo

MESES_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


# ---------------------------------------------------------------------
# Eixos no formato brasileiro
# ---------------------------------------------------------------------
def _nome_eixo(eixo: str) -> str:
    """'x' -> 'xaxis', 'x4' -> 'xaxis4' (nome do eixo no layout do Plotly)."""
    return f"{eixo[0]}axis{eixo[1:]}"


def eixo_mensal(fig: go.Figure, datas, eixo: str = "x", max_rotulos: int = 8) -> go.Figure:
    """Rótulos de mês em português ('jan/25'), no máximo `max_rotulos`.
    O Plotly sozinho escreve os meses em inglês ('Jan 2025')."""
    meses = pd.to_datetime(pd.Series(list(datas)), errors="coerce").dropna()
    meses = sorted(meses.dt.to_period("M").dt.to_timestamp().unique())
    if not meses:
        return fig
    passo = max(1, -(-len(meses) // max_rotulos))
    valores = meses[::passo]
    fig.update_layout({_nome_eixo(eixo): dict(tickvals=valores, tickangle=0,
                                              ticktext=[f"{MESES_PT[d.month - 1]}/{d:%y}" for d in valores])})
    return fig


def _passo_bonito(maximo: float, n: int = 5) -> float:
    bruto = maximo / n
    expoente = 10 ** math.floor(math.log10(bruto))
    for f in (1, 2, 2.5, 5, 10):
        if bruto / expoente <= f:
            return f * expoente
    return 10 * expoente


def _rotulo_moeda(valor: float, passo: float) -> str:
    """'R$ 0', 'R$ 250 mil', 'R$ 1,5 mi' — casas decimais só quando o passo precisa."""
    if valor == 0:
        return "R$ 0"
    if abs(valor) >= 1_000_000 or passo >= 1_000_000:
        casas = 0 if passo % 1_000_000 == 0 else (1 if passo % 100_000 == 0 else 2)
        return f"R$ {num(valor / 1_000_000, casas)} mi"
    if abs(valor) >= 1_000 or passo >= 1_000:
        casas = 0 if passo % 1_000 == 0 else 1
        return f"R$ {num(valor / 1_000, casas)} mil"
    return f"R$ {num(valor, 0)}"


def eixo_moeda(fig: go.Figure, maximo: float, eixo: str = "y", n: int = 5) -> go.Figure:
    """Marcas do eixo em reais no formato brasileiro (R$ 250 mil, R$ 1,5 mi)."""
    if maximo is None or not maximo > 0:
        return fig
    passo = _passo_bonito(float(maximo), n)
    valores = [i * passo for i in range(int(math.ceil(maximo / passo)) + 1)]
    fig.update_layout({_nome_eixo(eixo): dict(tickvals=valores, ticktext=[_rotulo_moeda(v, passo) for v in valores],
                                           tickprefix="", tickformat="")})
    return fig


def _altura(n: int, por_item: int = 30, minimo: int = 220) -> int:
    return max(minimo, 70 + por_item * n)


# ---------------------------------------------------------------------
# Rótulos de pontos sem sobreposição
# ---------------------------------------------------------------------
# Para cada ponto, testa 8 posições do rótulo (acima, abaixo, à direita...)
# e escolhe a que menos encosta nos outros rótulos e bolinhas. É uma
# estimativa em pixels (largura do texto ~7 px por letra), suficiente
# para separar tags vizinhas como "P-102" e "V-501".
_POSICOES = [("top center", 0, 1), ("bottom center", 0, -1), ("middle right", 1, 0), ("middle left", -1, 0),
             ("top right", 1, 1), ("top left", -1, 1), ("bottom right", 1, -1), ("bottom left", -1, -1)]


def _intersecao(a, b) -> float:
    largura = min(a[2], b[2]) - max(a[0], b[0])
    altura = min(a[3], b[3]) - max(a[1], b[1])
    return largura * altura if largura > 0 and altura > 0 else 0.0


def posicoes_rotulos(xs, ys, textos, faixa_x, faixa_y, largura: float = 420, altura: float = 280,
                     marcador: float = 14, obstaculos: list | None = None) -> list[str]:
    """textposition de cada ponto. faixa_x/faixa_y = intervalo visível dos eixos;
    largura/altura = tamanho aproximado da área do gráfico em pixels."""
    def px(v, faixa, total):
        return (float(v) - faixa[0]) / (faixa[1] - faixa[0]) * total

    pontos = [(px(x, faixa_x, largura), px(y, faixa_y, altura)) for x, y in zip(xs, ys)]
    meio = marcador / 2
    caixas = [(cx - meio, cy - meio, cx + meio, cy + meio) for cx, cy in pontos] + list(obstaculos or [])
    escolhas = []
    for (cx, cy), texto in zip(pontos, textos):
        w, h = 7.2 * len(str(texto)) + 4, 14
        melhor = None
        for nome, dx, dy in _POSICOES:
            x0 = cx - w / 2 if dx == 0 else (cx + meio + 2 if dx > 0 else cx - meio - 2 - w)
            y0 = cy - h / 2 if dy == 0 else (cy + meio + 1 if dy > 0 else cy - meio - 1 - h)
            caixa = (x0, y0, x0 + w, y0 + h)
            fora = caixa[0] < 0 or caixa[2] > largura or caixa[1] < 0 or caixa[3] > altura
            custo = sum(_intersecao(caixa, c) for c in caixas) + (500 if fora else 0)
            if melhor is None or custo < melhor[0]:
                melhor = (custo, nome, caixa)
            if custo == 0:
                break
        escolhas.append(melhor[1])
        caixas.append(melhor[2])
    return escolhas


# ---------------------------------------------------------------------
# Risco e prioridade
# ---------------------------------------------------------------------
def ranking_risco(prev: pd.DataFrame, titulo: str = "Índice de risco por equipamento") -> go.Figure:
    df = prev.sort_values("risco_falha")
    fig = go.Figure(go.Bar(
        x=df["risco_falha"], y=df["equipamento"], orientation="h",
        marker_color=[STATUS_COLORS.get(s, TEXTO_2) for s in df["classificacao_risco"]],
        text=[f"{v:.0f}" for v in df["risco_falha"]], textposition="outside",
        customdata=df["classificacao_risco"],
        hovertemplate="<b>%{y}</b><br>Índice de risco: %{x:.0f}<br>%{customdata}<extra></extra>",
    ))
    for limite in LIMITES_RISCO:
        fig.add_vline(x=limite, line_width=1, line_dash="dot", line_color=BORDA, layer="below")
    fig.update_layout(title=titulo, height=_altura(len(df)), xaxis=dict(range=[0, 105], title="Índice de risco do modelo (0–100)"),
                      yaxis=dict(title=None, showgrid=False), showlegend=False)
    return fig


def matriz_risco_criticidade(visao: pd.DataFrame) -> go.Figure:
    """Índice de risco (x) × criticidade operacional (y): o canto
    superior direito é onde a prioridade é máxima."""
    ordem = {"Baixa": 1, "Média": 2, "Alta": 3}
    df = visao.dropna(subset=["risco_falha", "criticidade"]).copy()
    df = df.sort_values("risco_falha")
    # pequenos deslocamentos verticais alternados para bolinhas da mesma criticidade
    df["y"] = df["criticidade"].map(ordem) + df.groupby("criticidade").cumcount().map(lambda i: (0, 0.14, -0.14)[i % 3])
    faixa_x, faixa_y = (0, 105), (0.5, 3.6)
    altura = 380
    caixa_rotulo = [(420 * 0.62, 280 - 16, 420, 280)]  # texto "Prioridade máxima" no canto
    posicoes = posicoes_rotulos(df["risco_falha"], df["y"], df["equipamento"], faixa_x, faixa_y,
                                largura=420, altura=280, obstaculos=caixa_rotulo)
    fig = go.Figure()
    fig.add_shape(type="rect", x0=60, x1=105, y0=2.5, y1=3.6, fillcolor=STATUS_FUNDO["Crítico"], line_width=0, layer="below")
    fig.add_annotation(x=104, y=3.58, text="Prioridade máxima", showarrow=False, xanchor="right", yanchor="top",
                       font=dict(color=STATUS_COLORS["Crítico"], size=12))
    fig.add_trace(go.Scatter(
        x=df["risco_falha"], y=df["y"], mode="markers+text", text=df["equipamento"], textposition=posicoes,
        textfont=dict(size=11, color=TEXTO),
        marker=dict(size=14, color=[STATUS_COLORS.get(s, TEXTO_2) for s in df["classificacao_risco"]],
                    line=dict(color=SUPERFICIE, width=1.5)),
        customdata=df[["criticidade", "classificacao_risco"]],
        hovertemplate="<b>%{text}</b><br>Índice de risco: %{x:.0f}<br>Criticidade: %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
    ))
    fig.update_layout(title="Índice de risco × criticidade operacional", height=altura, showlegend=False,
                      xaxis=dict(range=list(faixa_x), title="Índice de risco do modelo (0–100)"),
                      yaxis=dict(tickvals=[1, 2, 3], ticktext=["Baixa", "Média", "Alta"], range=list(faixa_y),
                                 title="Criticidade", showgrid=False))
    return fig


def linha_do_tempo_prazos(plano: pd.DataFrame, hoje: pd.Timestamp, horizonte: int = 60) -> go.Figure:
    """Quando cada equipamento precisa de manutenção, nos próximos `horizonte`
    dias. plano: saída de BaseConhecimento.plano_agendamento() (ordem de prioridade)."""
    df = plano.copy()
    df["data_limite"] = pd.to_datetime(df["data_limite"])
    hoje = pd.Timestamp(hoje).normalize()
    ordem = df["equipamento"].tolist()  # o primeiro da prioridade fica no topo
    fig = go.Figure()
    for status in ORDEM_STATUS:
        sub = df[df["classificacao_risco"] == status]
        if len(sub) == 0:
            continue
        xs, ys = [], []
        for r in sub.itertuples():
            xs += [hoje, r.data_limite, None]
            ys += [r.equipamento, r.equipamento, None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=STATUS_COLORS[status], width=4),
                                 opacity=0.3, hoverinfo="skip", showlegend=False))
        rotulos = ["Imediato" if d <= hoje else f"{d:%d/%m}" for d in sub["data_limite"]]
        fig.add_trace(go.Scatter(
            x=sub["data_limite"], y=sub["equipamento"], mode="markers+text", name=status,
            marker=dict(size=12, color=STATUS_COLORS[status], line=dict(color=SUPERFICIE, width=1.5)),
            text=rotulos, textposition="middle right", textfont=dict(size=11, color=TEXTO_2),
            customdata=sub[["prazo", "risco_falha"]],
            hovertemplate="<b>%{y}</b> · " + status + "<br>Prazo: %{customdata[0]}<br>Índice de risco: %{customdata[1]:.0f}<extra></extra>",
        ))
    fig.add_shape(type="line", x0=hoje, x1=hoje, y0=0, y1=1, yref="paper", line=dict(color=TEXTO_2, width=1, dash="dot"))
    fig.add_annotation(x=hoje, y=1, yref="paper", text="Hoje", showarrow=False, yanchor="bottom",
                       font=dict(size=11, color=TEXTO_2))
    fig.update_layout(
        title=f"Prazos de manutenção (próximos {horizonte} dias)", height=_altura(len(df), 30, 260),
        margin=dict(t=28),
        xaxis=dict(range=[hoje - pd.Timedelta(days=2), hoje + pd.Timedelta(days=horizonte + 10)],
                   tickformat="%d/%m", dtick=7 * 24 * 3600 * 1000, hoverformat="%d/%m/%Y"),
        yaxis=dict(categoryorder="array", categoryarray=ordem[::-1], showgrid=False),
        legend=dict(y=1.06),
    )
    return fig


# ---------------------------------------------------------------------
# Falhas e custos
# ---------------------------------------------------------------------
def falhas_por_mes(hist: pd.DataFrame, meses: int = 24) -> go.Figure:
    df = hist.dropna(subset=["data"]).copy()
    df["mes"] = df["data"].dt.to_period("M").dt.to_timestamp()
    serie = df.groupby("mes").agg(falhas=("falhou", "sum"), custo=("custo_manutencao", "sum")).reset_index().tail(meses)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=serie["mes"], y=serie["falhas"], name="Falhas", marker_color=AZUL_CLARO,
                         hovertemplate="%{x|%m/%Y}: %{y} falhas<extra></extra>"))
    media = serie["falhas"].rolling(3, min_periods=1).mean()
    fig.add_trace(go.Scatter(x=serie["mes"], y=media, name="Média móvel (3 meses)", mode="lines",
                             line=dict(color=PRIMARIA, width=2.5),
                             hovertemplate="%{x|%m/%Y}: média %{y:.1f}<extra></extra>"))
    fig.update_layout(title=f"Falhas por mês (últimos {meses} meses)", height=380, yaxis_title=None, xaxis_title=None,
                      bargap=0.25, yaxis=dict(tickformat=",d"))
    return eixo_mensal(fig, serie["mes"])


def _ordem_tipos(tipos) -> list[str]:
    base = ["Preventiva", "Corretiva"]
    return sorted(tipos, key=lambda t: (base.index(t) if t in base else len(base), t))


def custo_mensal_por_tipo(hist: pd.DataFrame, meses: int = 24) -> go.Figure:
    """Custo mensal empilhado com TODOS os tipos de manutenção."""
    df = hist.dropna(subset=["data"]).copy()
    df["mes"] = df["data"].dt.to_period("M").dt.to_timestamp()
    tabela = df.pivot_table(index="mes", columns="tipo_manutencao", values="custo_manutencao", aggfunc="sum").fillna(0).tail(meses)
    tipos = _ordem_tipos(list(tabela.columns))
    outros = [t for t in tipos if t not in ("Preventiva", "Corretiva")]
    fig = go.Figure()
    for tipo in tipos:
        fig.add_trace(go.Bar(x=tabela.index, y=tabela[tipo], name=tipo, marker_color=cor_tipo_manutencao(tipo, outros),
                             hovertemplate="%{x|%m/%Y}: R$ %{y:,.0f}<extra>" + tipo + "</extra>"))
    fig.update_layout(barmode="stack", title=f"Custo mensal por tipo de manutenção (últimos {meses} meses)", height=340)
    eixo_moeda(fig, tabela.sum(axis=1).max(), "y")
    return eixo_mensal(fig, tabela.index)


def custo_por_equipamento(custos: pd.DataFrame) -> go.Figure:
    """custos: saída de BaseConhecimento.custos_por_equipamento() — uma
    coluna por tipo + 'total'. A barra empilhada soma o custo total."""
    df = custos.sort_values("total")
    tipos = _ordem_tipos([c for c in df.columns if c not in ("equipamento", "total")])
    outros = [t for t in tipos if t not in ("Preventiva", "Corretiva")]
    fig = go.Figure()
    for tipo in tipos:
        fig.add_trace(go.Bar(y=df["equipamento"], x=df[tipo], name=tipo, orientation="h",
                             marker_color=cor_tipo_manutencao(tipo, outros),
                             customdata=df["total"],
                             hovertemplate="%{y}: R$ %{x:,.0f} de R$ %{customdata:,.0f}<extra>" + tipo + "</extra>"))
    fig.update_layout(barmode="stack", title="Custo por equipamento, por tipo de manutenção",
                      height=_altura(len(df)), yaxis=dict(showgrid=False))
    return eixo_moeda(fig, df["total"].max(), "x")


def barras_simples(df: pd.DataFrame, x: str, y: str, titulo: str, horizontal: bool = False,
                   formato: str = ",.0f", prefixo: str = "", sufixo: str = "", cor: str = PRIMARIA,
                   altura: int | None = None) -> go.Figure:
    if horizontal:
        df = df.sort_values(y)
        fig = go.Figure(go.Bar(x=df[y], y=df[x].astype(str), orientation="h", marker_color=cor,
                               hovertemplate=f"%{{y}}: {prefixo}%{{x:{formato}}}{sufixo}<extra></extra>"))
        fig.update_layout(height=altura or _altura(len(df)), xaxis=dict(tickprefix=prefixo, ticksuffix=sufixo),
                          yaxis=dict(showgrid=False, ticksuffix="  "))
        if prefixo.strip() == "R$":
            eixo_moeda(fig, df[y].max(), "x")
    else:
        fig = go.Figure(go.Bar(x=df[x].astype(str), y=df[y], marker_color=cor,
                               hovertemplate=f"%{{x}}: {prefixo}%{{y:{formato}}}{sufixo}<extra></extra>"))
        fig.update_layout(height=altura or 330, yaxis=dict(tickprefix=prefixo, ticksuffix=sufixo))
        if prefixo.strip() == "R$":
            eixo_moeda(fig, df[y].max(), "y")
    fig.update_layout(title=titulo, showlegend=False)
    return fig


# ---------------------------------------------------------------------
# Confiabilidade
# ---------------------------------------------------------------------
def pareto_falhas(ind: pd.DataFrame) -> go.Figure:
    df = ind[["equipamento", "numero_falhas"]].sort_values("numero_falhas", ascending=False)
    total = df["numero_falhas"].sum() or 1
    acumulado = df["numero_falhas"].cumsum() / total * 100
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df["equipamento"], y=df["numero_falhas"], name="Falhas", marker_color=PRIMARIA,
                         hovertemplate="%{x}: %{y} falhas<extra></extra>"))
    fig.add_trace(go.Scatter(x=df["equipamento"], y=acumulado, name="% acumulado", yaxis="y2", mode="lines+markers",
                             line=dict(color=COR_CORRETIVA, width=2), hovertemplate="%{x}: %{y:.0f}% acumulado<extra></extra>"))
    fig.add_hline(y=80, line_dash="dot", line_color=BORDA, yref="y2")
    fig.update_layout(title="Pareto de falhas por equipamento", height=380,
                      xaxis=dict(tickangle=-45),
                      yaxis=dict(tickformat=",d"),
                      yaxis2=dict(overlaying="y", side="right", range=[0, 105], tickvals=[0, 25, 50, 80, 100],
                                  ticktext=["0%", "25%", "50%", "80%", "100%"], showgrid=False, automargin=True,
                                  tickfont=dict(size=12, color=TEXTO_2)))
    return fig


def mtbf_mttr(ind: pd.DataFrame, visao: pd.DataFrame | None = None) -> go.Figure:
    df = ind.dropna(subset=["mtbf_horas", "mttr_horas"]).copy()
    if visao is not None and "classificacao_risco" in visao.columns:
        df = df.merge(visao[["equipamento", "classificacao_risco"]], on="equipamento", how="left")
    else:
        df["classificacao_risco"] = None
    cores = [STATUS_COLORS.get(s, PRIMARIA) for s in df["classificacao_risco"]]
    med_x, med_y = df["mtbf_horas"].median(), df["mttr_horas"].median()
    faixa_x = (0, max(1.0, df["mtbf_horas"].max()) * 1.1)
    amplitude = max(df["mttr_horas"].max() - df["mttr_horas"].min(), 1)
    faixa_y = (max(0, df["mttr_horas"].min() - amplitude * 0.15), df["mttr_horas"].max() + amplitude * 0.25)
    texto_quadrante = "Quebra muito e demora a voltar"
    caixa = [(0, 280 - 18, 7 * len(texto_quadrante) + 8, 280)]
    posicoes = posicoes_rotulos(df["mtbf_horas"], df["mttr_horas"], df["equipamento"], faixa_x, faixa_y,
                                largura=420, altura=280, obstaculos=caixa)
    fig = go.Figure()
    # quadrante crítico: MTBF abaixo da mediana (quebra mais) e MTTR acima (demora a voltar)
    fig.add_shape(type="rect", x0=faixa_x[0], x1=med_x, y0=med_y, y1=faixa_y[1], fillcolor=STATUS_FUNDO["Crítico"],
                  line_width=0, layer="below")
    fig.add_annotation(x=faixa_x[0], y=faixa_y[1], text=texto_quadrante, showarrow=False, xanchor="left", yanchor="top",
                       xshift=4, yshift=-2, font=dict(size=11, color=STATUS_COLORS["Crítico"]))
    fig.add_vline(x=med_x, line_dash="dot", line_color=BORDA)
    fig.add_hline(y=med_y, line_dash="dot", line_color=BORDA)
    fig.add_trace(go.Scatter(
        x=df["mtbf_horas"], y=df["mttr_horas"], mode="markers+text", text=df["equipamento"], textposition=posicoes,
        textfont=dict(size=11, color=TEXTO),
        marker=dict(size=13, color=cores, line=dict(color=SUPERFICIE, width=1.5)),
        hovertemplate="<b>%{text}</b><br>MTBF: %{x:,.0f} h<br>MTTR: %{y:,.1f} h<extra></extra>",
    ))
    fig.update_layout(title="MTBF × MTTR por equipamento (linhas = medianas)", height=380, showlegend=False,
                      xaxis=dict(title="MTBF (h) — maior é melhor", tickformat=",.0f", range=list(faixa_x)),
                      yaxis=dict(title="MTTR (h) — menor é melhor", range=list(faixa_y)))
    return fig


def disponibilidade_meta(ind: pd.DataFrame, meta: float = 97.0) -> go.Figure:
    """Pirulito (lollipop) da disponibilidade por equipamento, com a meta.
    Vermelho = abaixo da meta. O pior fica no topo."""
    df = ind[["equipamento", "disponibilidade_pct"]].dropna().sort_values("disponibilidade_pct", ascending=False)
    minimo = math.floor(min(meta - 3, df["disponibilidade_pct"].min() - 1)) if len(df) else meta - 3
    abaixo = df["disponibilidade_pct"] < meta
    fig = go.Figure()
    xs, ys = [], []
    for r in df.itertuples():
        xs += [minimo, r.disponibilidade_pct, None]
        ys += [r.equipamento, r.equipamento, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=BORDA, width=2), hoverinfo="skip", showlegend=False))
    for nome, mascara, cor in (("Abaixo da meta", abaixo, STATUS_COLORS["Crítico"]), ("Na meta ou acima", ~abaixo, PRIMARIA)):
        sub = df[mascara]
        if len(sub) == 0:
            continue
        fig.add_trace(go.Scatter(
            x=sub["disponibilidade_pct"], y=sub["equipamento"], mode="markers+text", name=nome,
            marker=dict(size=11, color=cor, line=dict(color=SUPERFICIE, width=1.5)),
            text=[num(v, 1) + "%" for v in sub["disponibilidade_pct"]], textposition="middle right",
            textfont=dict(size=11, color=TEXTO_2), cliponaxis=False,
            hovertemplate="<b>%{y}</b>: %{x:.1f}%<extra>" + nome + "</extra>"))
    fig.add_shape(type="line", x0=meta, x1=meta, y0=0, y1=1, yref="paper", line=dict(color=TEXTO_2, width=1, dash="dash"))
    fig.add_annotation(x=meta, y=1, yref="paper", text=f"Meta {num(meta, 0)}%", showarrow=False, yanchor="bottom",
                       font=dict(size=11, color=TEXTO_2))
    fig.update_layout(title="Disponibilidade por equipamento", height=_altura(len(df), 30, 260), margin=dict(t=28, r=48),
                      xaxis=dict(range=[minimo, 100.4], ticksuffix="%"),
                      yaxis=dict(categoryorder="array", categoryarray=df["equipamento"].tolist(), showgrid=False),
                      legend=dict(y=1.06, x=0))
    return fig


# ---------------------------------------------------------------------
# Equipamento
# ---------------------------------------------------------------------
def tendencia_sensores(hist_equip: pd.DataFrame, variaveis: list[str], nomes: dict[str, str]) -> go.Figure:
    """Uma faixa por sensor (média semanal), todas com o MESMO eixo de tempo.
    Passar o mouse mostra os valores de todos os sensores na mesma data.
    As falhas aparecem uma única vez, na faixa de baixo."""
    from plotly.subplots import make_subplots

    df = hist_equip.dropna(subset=["data"]).sort_values("data")
    semanal = df.set_index("data")[variaveis].resample("W").mean().dropna(how="all")
    falhas = df[df["falhou"] == 1]["data"] if "falhou" in df.columns else pd.Series(dtype="datetime64[ns]")
    n = len(variaveis)
    titulos = [nomes.get(v, v) for v in variaveis] + [f"Falhas registradas ({len(falhas)})"]
    fig = make_subplots(rows=n + 1, cols=1, shared_xaxes=True, vertical_spacing=0.05,
                        row_heights=[1] * n + [0.28], subplot_titles=titulos)
    for i, v in enumerate(variaveis, 1):
        fig.add_trace(go.Scatter(x=semanal.index, y=semanal[v], mode="lines", line=dict(color=PRIMARIA, width=1.6),
                                 name=nomes.get(v, v), hovertemplate="%{y:,.2f}"), row=i, col=1)
    fig.add_trace(go.Scatter(x=falhas, y=[0] * len(falhas), mode="markers", name="Falha",
                             marker=dict(symbol="line-ns-open", size=14, color=STATUS_COLORS["Crítico"], line=dict(width=2)),
                             hovertemplate="falha"), row=n + 1, col=1)
    fig.update_yaxes(visible=False, range=[-1, 1], row=n + 1, col=1)
    fig.update_xaxes(showspikes=True, spikemode="across", spikesnap="cursor", spikecolor=TEXTO_2, spikethickness=1,
                     spikedash="dot", hoverformat="%d/%m/%Y")
    fig.update_layout(height=140 * n + 120, showlegend=False, margin=dict(t=28), hovermode="x unified",
                      title="Sensores (média semanal) e falhas")
    try:  # o hover unificado vale para todas as faixas (Plotly 5.21+)
        fig.update_layout(hoversubplots="axis")
    except ValueError:
        pass
    eixo_mensal(fig, semanal.index, eixo=f"x{n + 1}")
    for anotacao in fig.layout.annotations:
        anotacao.font = dict(size=12, color=TEXTO_2)
        anotacao.x = 0
        anotacao.xanchor = "left"
    return fig


# ---------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------
def matriz_confusao(vp: int, fp: int, vn: int, fn: int) -> go.Figure:
    """Acertos em verde-claro, erros em vermelho-claro; números grandes."""
    reais_sem, reais_com = (vn + fp) or 1, (fn + vp) or 1
    celulas = [  # (coluna, linha, valor, rótulo, acerto?)
        (0, 0, vn, f"acertos: sem falha<br>{num(vn / reais_sem * 100, 0)}% dos casos sem falha", True),
        (1, 0, fp, f"alarmes falsos<br>{num(fp / reais_sem * 100, 0)}% dos casos sem falha", False),
        (0, 1, fn, f"falhas não detectadas<br>{num(fn / reais_com * 100, 0)}% das falhas", False),
        (1, 1, vp, f"falhas detectadas<br>{num(vp / reais_com * 100, 0)}% das falhas", True),
    ]
    z = [[1, 0], [0, 1]]
    fig = go.Figure(go.Heatmap(z=z, x=["Previsto: sem falha", "Previsto: falha"], y=["Real: sem falha", "Real: falha"],
                               colorscale=[[0, STATUS_FUNDO["Crítico"]], [1, STATUS_FUNDO["Normal"]]],
                               showscale=False, hoverinfo="skip", xgap=4, ygap=4))
    for coluna, linha, valor, rotulo, acerto in celulas:
        cor = STATUS_COLORS["Normal"] if acerto else STATUS_COLORS["Crítico"]
        fig.add_annotation(x=coluna, y=linha, showarrow=False, yshift=12,
                           text=f"<b>{num(valor, 0)}</b>", font=dict(family=FONTE_TITULO, size=30, color=TEXTO))
        fig.add_annotation(x=coluna, y=linha, showarrow=False, yshift=-18, text=rotulo,
                           font=dict(size=11, color=cor))
    fig.update_layout(title="Matriz de confusão (base de teste)", height=340,
                      yaxis=dict(autorange="reversed", showgrid=False), xaxis=dict(showgrid=False, side="bottom"))
    return fig


def importancia_variaveis(importancias: dict[str, float], nomes: dict[str, str]) -> go.Figure:
    """Participação (%) de cada variável na decisão do modelo."""
    total = sum(importancias.values()) or 1
    df = pd.DataFrame({"variavel": [nomes.get(k, k) for k in importancias],
                       "importancia": [v / total * 100 for v in importancias.values()]})
    fig = barras_simples(df, "variavel", "importancia", "Peso de cada variável no modelo", horizontal=True,
                         formato=".1f", sufixo="%")
    fig.update_traces(text=[num(v, 0) + "%" for v in df.sort_values("importancia")["importancia"]],
                      textposition="outside", cliponaxis=False, textfont=dict(size=11, color=TEXTO_2))
    fig.update_layout(margin=dict(r=40))
    return fig


# ---------------------------------------------------------------------
# Gráficos pedidos pelo assistente
# ---------------------------------------------------------------------
def de_especificacao(g: Grafico) -> go.Figure | None:
    """Desenha o gráfico pedido pelo assistente."""
    df = g.dados
    if df is None or len(df) == 0 or g.x not in df.columns or g.y not in df.columns:
        return None
    prefixo = "R$ " if g.unidade == "R$" else ""
    sufixo = "%" if g.unidade == "%" else ""
    escala_0_100 = g.unidade in ("%", "índice")
    if g.tipo == "linha":
        fig = go.Figure(go.Scatter(x=df[g.x], y=df[g.y], mode="lines+markers", line=dict(color=PRIMARIA, width=2),
                                   marker=dict(size=5)))
        fig.update_layout(title=g.titulo, height=300, yaxis=dict(tickprefix=prefixo, ticksuffix=sufixo))
        if pd.api.types.is_datetime64_any_dtype(df[g.x]):
            eixo_mensal(fig, df[g.x])
        return fig
    cores = PRIMARIA
    if g.cor and g.cor in df.columns:
        cores = [STATUS_COLORS.get(v, PRIMARIA) for v in df[g.cor]]
    if g.tipo == "barra_h":
        d = df.iloc[::-1]
        if isinstance(cores, list):
            cores = cores[::-1]
        fig = go.Figure(go.Bar(x=d[g.y], y=d[g.x].astype(str), orientation="h", marker_color=cores,
                               hovertemplate=f"%{{y}}: {prefixo}%{{x:,.1f}}{sufixo}<extra></extra>"))
        eixo = dict(tickprefix=prefixo, ticksuffix=sufixo)
        if escala_0_100:
            eixo["range"] = [0, 100]
        fig.update_layout(title=g.titulo, height=_altura(len(d), 28, 200), xaxis=eixo, yaxis=dict(showgrid=False),
                          margin=dict(b=24))
        return fig
    fig = go.Figure(go.Bar(x=df[g.x].astype(str), y=df[g.y], marker_color=cores,
                           hovertemplate=f"%{{x}}: {prefixo}%{{y:,.1f}}{sufixo}<extra></extra>"))
    eixo = dict(tickprefix=prefixo, ticksuffix=sufixo)
    if escala_0_100:
        eixo["range"] = [0, 100]
    fig.update_layout(title=g.titulo, height=300, yaxis=eixo)
    return fig


__all__ = [n for n in dir() if not n.startswith("_")] + ["ORDEM_STATUS"]
