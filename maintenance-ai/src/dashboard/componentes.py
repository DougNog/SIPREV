"""
src/dashboard/componentes.py
===============================
Peças de interface do painel. Todas as páginas montam a tela com estas
funções, por isso a aparência fica igual em todo lugar:

  page_header  cabeçalho da página (título, subtítulo e "chips" à direita)
  kpi_grid     grade de indicadores com a mesma altura (usa kpi_card)
  status_pill  pílula de status: bolinha colorida + nome (sem emoji)
  risk_bar     barra do índice de risco (0–100) com marcas em 30/60/80
  card         card branco com título; gráficos e tabelas vão dentro dele
  grafico      atalho: card + gráfico Plotly (o título sai do gráfico e vai para o card)
  tabela       tabela com números no formato brasileiro e status em pílulas

As funções antigas (cabecalho, faixa_kpis) continuam existindo e chamam as
novas, para nenhuma página quebrar.
"""

from __future__ import annotations

import html
import re
import unicodedata
from urllib.parse import quote

import pandas as pd
import streamlit as st

from src.assistant.base import NOTA_RISCO
from src.assistant.formatacao import brl, num, pct
from src.dashboard.theme import (
    CONFIG_PLOTLY,
    LIMITES_RISCO,
    PRIMARIA_FUNDO,
    ORDEM_STATUS,
    STATUS_COLORS,
    STATUS_PILL_FUNDO,
    TEXTO_APOIO,
    aplicar_tema,
    cor_status,
)


def _e(texto) -> str:
    """Escapa texto para colocar dentro do HTML com segurança."""
    return html.escape("" if texto is None else str(texto))


def _html(conteudo: str) -> None:
    st.markdown(conteudo, unsafe_allow_html=True)


# ---------------------------------------------------------------------
# Chaves estáveis para os cards
# ---------------------------------------------------------------------
# O Streamlit cria a classe CSS "st-key-<key>" para um container com key.
# É assim que o CSS do tema encontra os cards. A key precisa ser única em
# cada execução da página e igual entre execuções (senão o gráfico perde
# o zoom a cada clique), por isso é derivada do título.
def nova_execucao() -> None:
    """Chamada no início de cada execução do app (zera o contador de keys)."""
    st.session_state["_mai_chaves"] = {}


def _slug(texto: str) -> str:
    ascii_ = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_).strip("-")[:40] or "card"


def _chave_card(base: str | None) -> str:
    slug = _slug(base or "card")
    usadas = st.session_state.setdefault("_mai_chaves", {})
    n = usadas.get(slug, 0)
    usadas[slug] = n + 1
    return f"mai-card-{slug}" + (f"-{n + 1}" if n else "")


# ---------------------------------------------------------------------
# Cabeçalho da página
# ---------------------------------------------------------------------
def page_header(titulo: str, subtitulo: str = "", chips: list | None = None) -> None:
    """chips: textos ou dicts {'texto', 'ativo'?, 'reservado'?, 'dica'?}.
    Um chip 'reservado' ocupa o espaço mas fica invisível: assim o cabeçalho
    não "pula" quando o chip de filtros aparece ou some."""
    partes = []
    for chip in chips or []:
        if isinstance(chip, str):
            chip = {"texto": chip}
        classes = "mai-chip" + (" ativo" if chip.get("ativo") else "") + (" reservado" if chip.get("reservado") else "")
        dica = f" title='{_e(chip['dica'])}'" if chip.get("dica") else ""
        oculto = " aria-hidden='true'" if chip.get("reservado") else ""
        partes.append(f"<span class='{classes}'{dica}{oculto}>{_e(chip['texto'])}</span>")
    _html(
        "<header class='mai-header'><div class='mai-header-texto'>"
        f"<h1>{_e(titulo)}</h1>" + (f"<p>{_e(subtitulo)}</p>" if subtitulo else "") + "</div>"
        + (f"<div class='mai-chips'>{''.join(partes)}</div>" if partes else "")
        + "</header>"
    )


def cabecalho(titulo: str, subtitulo: str = "", referencia: str | list = "") -> None:
    """Compatibilidade: aceita a lista de chips ou o texto antigo 'a · b · c'."""
    if isinstance(referencia, str):
        texto = re.sub(r"<[^>]+>", "", referencia)
        referencia = [t.strip() for t in texto.split("·") if t.strip()]
    page_header(titulo, subtitulo, referencia)


# ---------------------------------------------------------------------
# Indicadores
# ---------------------------------------------------------------------
def kpi_card(rotulo: str, valor, nota: str | None = None, status: str | None = None,
             alerta: bool = False, dica: str | None = None) -> str:
    """HTML de um indicador. status pinta a marca lateral e a bolinha com a
    cor do status; alerta (sem status) usa a marca laranja de "ver isso"."""
    acento = cor_status(status) if status else (STATUS_COLORS["Alto risco"] if alerta else None)
    estilo = f" style='--mai-acento:{acento}'" if acento else ""
    bolinha = "<i aria-hidden='true'></i>" if status else ""
    nota_html = f"<div class='nota'>{_e(nota)}</div>" if nota else ""
    # <details> abre/fecha no clique sem JavaScript (e funciona pelo teclado)
    ajuda = (f"<details class='mai-ajuda'><summary aria-label='O que significa {_e(rotulo)}'></summary>"
             f"<div class='texto'>{_e(dica)}</div></details>") if dica else ""
    return (f"<div class='mai-kpi'{estilo}><div class='mai-rotulo'>{bolinha}<span>{_e(rotulo)}</span>{ajuda}</div>"
            f"<div class='valor'>{_e(valor)}</div>{nota_html}</div>")


def kpi_grid(itens: list[dict]) -> None:
    """itens: [{'rotulo', 'valor', 'nota'?, 'status'?, 'alerta'?, 'dica'?}].
    Grade com colunas de no mínimo 160 px; todos os cards da linha com a mesma altura."""
    cards = "".join(kpi_card(it["rotulo"], it["valor"], it.get("nota"), it.get("status"),
                             bool(it.get("alerta")), it.get("dica")) for it in itens)
    _html(f"<div class='mai-kpis'>{cards}</div>")


faixa_kpis = kpi_grid  # nome antigo


# ---------------------------------------------------------------------
# Status e risco
# ---------------------------------------------------------------------
def status_pill(status: str, grande: bool = False) -> str:
    """HTML da pílula de status: bolinha na cor do status + nome escrito."""
    cor = cor_status(status)
    fundo = STATUS_PILL_FUNDO.get(status, "#EEF2F6")
    classe = "mai-pill grande" if grande else "mai-pill"
    return (f"<span class='{classe}' style='--mai-pill-cor:{cor};--mai-pill-fundo:{fundo}'>"
            f"<i aria-hidden='true'></i>{_e(status)}</span>")


def risk_bar_html(valor: float | None, status: str | None = None, grande: bool = False,
                  mostrar_valor: bool = True, escala: bool = False) -> str:
    """Barra horizontal do índice de risco (0–100). As marcas brancas em
    30, 60 e 80 são os limites entre Normal, Atenção, Alto risco e Crítico."""
    if valor is None or pd.isna(valor):
        return "<div class='mai-riskbar'><span class='valor'>–</span></div>"
    v = max(0.0, min(100.0, float(valor)))
    cor = cor_status(status) if status else TEXTO_APOIO
    marcas = "".join(f"<span class='marca' style='left:{m}%'></span>" for m in LIMITES_RISCO)
    numero = f"<span class='valor'>{v:.0f}</span>" if mostrar_valor else ""
    barra = (f"<div class='mai-riskbar{' grande' if grande else ''}' role='meter' aria-valuemin='0' aria-valuemax='100' "
             f"aria-valuenow='{v:.0f}' aria-label='Índice de risco {v:.0f} de 100' title='{_e(NOTA_RISCO)}'>"
             f"<div class='trilho'><span class='preench' style='width:{v:.1f}%;background:{cor}'></span>{marcas}</div>"
             f"{numero}</div>")
    if escala:
        rotulos = "".join(f"<span style='left:{m}%'>{m}</span>" for m in (0, *LIMITES_RISCO, 100))
        barra += f"<div class='mai-riskbar-escala' aria-hidden='true'>{rotulos}</div>"
    return barra


def risk_bar(valor: float | None, status: str | None = None, grande: bool = False, escala: bool = False) -> None:
    _html(risk_bar_html(valor, status, grande=grande, escala=escala))


def status_texto(status: str) -> str:
    """Status como texto simples (para tabelas e textos; sem emoji)."""
    return "" if status is None else str(status)


# ---------------------------------------------------------------------
# Cards
# ---------------------------------------------------------------------
def _cabecalho_card(titulo: str | None, subtitulo: str | None) -> str:
    if not titulo and not subtitulo:
        return ""
    return ("<div class='mai-card-cab'><div>"
            + (f"<div class='mai-card-titulo'>{_e(titulo)}</div>" if titulo else "")
            + (f"<div class='mai-card-sub'>{_e(subtitulo)}</div>" if subtitulo else "")
            + "</div></div>")


def card(titulo: str | None = None, subtitulo: str | None = None, key: str | None = None):
    """Card branco com título. Uso:

        with card("Falhas por mês", "últimos 24 meses"):
            st.plotly_chart(...)
    """
    container = st.container(border=True, key=_chave_card(key or titulo))
    cab = _cabecalho_card(titulo, subtitulo)
    if cab:
        container.markdown(cab, unsafe_allow_html=True)
    return container


def grafico(fig, titulo: str | None = None, subtitulo: str | None = None, key: str | None = None,
            nota: str | None = None) -> None:
    """Card com um gráfico Plotly. O título do gráfico (fig.layout.title)
    sai de dentro do Plotly e vira o título do card, sempre alinhado igual."""
    if fig is None:
        return
    if titulo is None and fig.layout.title is not None and fig.layout.title.text:
        titulo = re.sub(r"<[^>]+>", " ", fig.layout.title.text).strip()
    aplicar_tema(fig)
    fig.update_layout(title_text=None)
    c = card(titulo, subtitulo, key=key)
    chave_fig = _chave_card(key or titulo or "grafico").replace("mai-card-", "mai-fig-", 1)
    c.plotly_chart(fig, width="stretch", config=CONFIG_PLOTLY, theme=None, key=chave_fig)
    if nota:
        c.caption(nota)


# ---------------------------------------------------------------------
# Quadro da planta
# ---------------------------------------------------------------------
def link_ficha(tag: str) -> str:
    """Endereço que abre a ficha do equipamento. Aponta para a raiz do app
    (com ?equip=TAG); o app então abre a página Equipamentos. Usar a raiz
    evita que o navegador procure arquivos do Streamlit dentro de /equipamentos/."""
    base = (st.get_option("server.baseUrlPath") or "").strip("/")
    raiz = f"/{base}/" if base else "/"
    return f"{raiz}?equip={quote(str(tag))}"


def _ordem_prioridade(df: pd.DataFrame) -> pd.DataFrame:
    """Mesma ordem do Plano e da barra lateral: prioridade e, no empate, risco."""
    colunas = [c for c in ("prioridade", "risco_falha") if c in df.columns]
    return df.sort_values(colunas, ascending=False) if colunas else df


def _contagem_status_html(df: pd.DataFrame) -> str:
    cont = df["classificacao_risco"].value_counts()
    itens = [f"<span class='mai-cont' title='{_e(s)}'><i style='background:{cor_status(s)}'></i>{int(cont[s])}</span>"
             for s in ORDEM_STATUS if cont.get(s, 0)]
    return f"<span class='mai-conts'>{''.join(itens)}</span>"


def quadro_planta(visao: pd.DataFrame) -> None:
    """Quadro estilo andon: equipamentos agrupados por área, na ordem de
    prioridade; cada bloco abre a ficha do equipamento."""
    if len(visao) == 0:
        st.info("Nenhum equipamento com os filtros atuais.")
        return
    df = visao.copy()
    df["area"] = df["area"].fillna("Sem área")
    df = _ordem_prioridade(df)
    colunas = []
    for area in df["area"].drop_duplicates():  # área com o equipamento mais prioritário primeiro
        da_area = df[df["area"] == area]
        tiles = []
        for r in da_area.itertuples():
            status = r.classificacao_risco
            info = f"{r.tipo_equipamento} · criticidade {str(r.criticidade).lower()}"
            tiles.append(
                f"<a class='mai-tile' href='{link_ficha(r.equipamento)}' target='_self' "
                f"style='border-left-color:{cor_status(status)}' "
                f"aria-label='{_e(r.equipamento)}: {_e(status)}, índice de risco {r.risco_falha:.0f} de 100'>"
                f"<div class='linha1'><span class='tag'>{_e(r.equipamento)}</span>{status_pill(status)}</div>"
                f"{risk_bar_html(r.risco_falha, status)}"
                f"<div class='info'>{_e(info)}</div></a>"
            )
        colunas.append(f"<div class='mai-area'><div class='mai-area-cab'><h4>{_e(area)}</h4>"
                       f"{_contagem_status_html(da_area)}</div>{''.join(tiles)}</div>")
    _html(f"<div class='mai-quadro'>{''.join(colunas)}</div>")


def legenda_status(contagem: dict | None = None) -> None:
    itens = []
    for s in ORDEM_STATUS:
        n = f" ({contagem.get(s, 0)})" if contagem is not None else ""
        itens.append(f"<span class='mai-leg'><i style='background:{cor_status(s)}'></i>{_e(s)}{n}</span>")
    faixas = "Índice de risco do modelo (0–100, não é probabilidade de falha): " \
             "Normal 0–30 · Atenção 30–60 · Alto risco 60–80 · Crítico 80–100"
    _html(f"<div class='mai-legenda'>{''.join(itens)}<span>{_e(faixas)}</span></div>")


# ---------------------------------------------------------------------
# Textos
# ---------------------------------------------------------------------
def bloco_acao(texto_md: str, urgente: bool = False) -> None:
    classe = "mai-acao urgente" if urgente else "mai-acao"
    corpo = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(texto_md))
    _html(f"<div class='{classe}'>{corpo}</div>")


def escapar_md(texto: str) -> str:
    """O Streamlit interpreta '$...$' como fórmula. Escapa o cifrão de 'R$'."""
    return (texto or "").replace("$", "\\$")


# ---------------------------------------------------------------------
# Tabelas
# ---------------------------------------------------------------------
def _formatador(coluna: str, serie: pd.Series):
    """Escolhe o formato brasileiro pelo nome/tipo da coluna."""
    nome = coluna.lower()
    if "r$" in nome:
        return lambda v: brl(v, 0)
    if pd.api.types.is_integer_dtype(serie):
        return lambda v: num(v, 0)
    if "(%)" in nome or "(h)" in nome or "%" in nome:
        return lambda v: num(v, 1)
    return lambda v: num(v, 2)


def tabela(df: pd.DataFrame, colunas_risco: tuple[str, ...] = ("Risco (%)", "Índice de risco"),
           altura: int | str | None = None, colunas_status: tuple[str, ...] = ("Status",),
           formatos: dict | None = None, destacar: list[int] | None = None) -> None:
    """st.dataframe padronizado:
      - colunas de risco viram barra 0–100;
      - colunas de status viram pílulas com a cor do status;
      - números no formato brasileiro (1.234,5 · R$ 1.234), seja qual for o idioma do navegador.
    altura: pixels, ou "content" para mostrar todas as linhas sem rolagem.
    formatos: {coluna: função(valor) -> texto} para casos especiais.
    destacar: posições das linhas que ganham fundo azul-claro (ex.: o modelo em uso)."""
    df = df.copy().reset_index(drop=True)
    config, fmt = {}, {}
    for c in df.columns:
        if c in colunas_risco:
            config[c] = st.column_config.ProgressColumn(c, format="%.0f", min_value=0, max_value=100, help=NOTA_RISCO)
        elif c in colunas_status and hasattr(st.column_config, "MultiselectColumn"):  # Streamlit 1.50+
            df[c] = df[c].map(lambda s: [s] if isinstance(s, str) and s else [])
            config[c] = st.column_config.MultiselectColumn(
                c, options=ORDEM_STATUS, color=[STATUS_PILL_FUNDO[s] for s in ORDEM_STATUS])
        elif formatos and c in formatos:
            fmt[c] = formatos[c]
        elif pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            fmt[c] = _formatador(c, df[c])
    dados = df.style.format(fmt, na_rep="–") if (fmt or destacar) else df
    if destacar:
        dados = dados.apply(lambda linha: [f"background-color: {PRIMARIA_FUNDO}" if linha.name in destacar else ""
                                           for _ in linha], axis=1)
    kwargs = {"height": altura} if altura else {}
    try:
        st.dataframe(dados, hide_index=True, width="stretch", column_config=config, **kwargs)
    except Exception:
        if altura != "content":
            raise
        # versões antigas do Streamlit não aceitam height="content"
        st.dataframe(dados, hide_index=True, width="stretch", column_config=config, height=35 * (len(df) + 1) + 3)


# ---------------------------------------------------------------------
# Peças específicas das páginas
# ---------------------------------------------------------------------
def _negrito(texto: str) -> str:
    """Escapa o texto e converte **negrito** do markdown em <b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(texto or ""))


def lista_acoes(itens: list[dict]) -> None:
    """'Onde agir primeiro': uma linha compacta por equipamento.
    itens: [{'tag', 'status', 'risco', 'prazo', 'acoes': [..]}], já na ordem de prioridade.
    A primeira ação aparece direto; as demais ficam em "Mais ações" (abre ao clicar)."""
    linhas = []
    for pos, it in enumerate(itens, 1):
        acoes = it.get("acoes") or ["Programar inspeção."]
        resto = ""
        if len(acoes) > 1:
            lis = "".join(f"<li>{_negrito(a)}</li>" for a in acoes[1:])
            resto = f"<details><summary>Mais {len(acoes) - 1} ações</summary><ul>{lis}</ul></details>"
        linhas.append(
            f"<div class='mai-acao-linha' style='--mai-acento:{cor_status(it['status'])}'>"
            f"<div class='topo'><span class='pos'>{pos}º</span>"
            f"<a class='tag' href='{link_ficha(it['tag'])}' target='_self'>{_e(it['tag'])}</a>"
            f"{status_pill(it['status'])}<span class='mai-chip'>índice {float(it['risco']):.0f}</span>"
            f"<span class='prazo'>{_e(it['prazo'])}</span></div>"
            f"<div class='texto'>{_negrito(acoes[0])}</div>{resto}</div>")
    _html(f"<div class='mai-acoes'>{''.join(linhas)}</div>")


def cartao_risco(valor: float | None, status: str) -> None:
    """Número grande do índice de risco + barra 0–100 com as faixas (substitui o medidor)."""
    numero = "–" if valor is None or pd.isna(valor) else f"{float(valor):.0f}"
    _html(f"<div class='mai-risco-grande'><div class='linha'><span class='numero'>"
          f"{numero}</span><span class='de'>/ 100</span>{status_pill(status, grande=True)}</div>"
          f"{risk_bar_html(valor, status, grande=True, mostrar_valor=False, escala=True)}</div>")


def tabela_plano(plano: pd.DataFrame) -> None:
    """Plano de manutenção em HTML: pílula de status, barra de risco na cor do
    status e textos que quebram linha (sem cortar e sem rolagem lateral).
    plano: colunas equipamento, classificacao_risco, risco_falha, criticidade,
    prazo, area, fatores — já na ordem de prioridade."""
    cab = ("<tr><th class='num'>#</th><th>Equipamento</th><th>Status</th><th class='risco'>Índice de risco</th>"
           "<th>Criticidade</th><th>Prazo</th><th>Área</th><th>Fatores do modelo</th></tr>")
    linhas = []
    for pos, r in enumerate(plano.itertuples(), 1):
        linhas.append(
            f"<tr><td class='num'>{pos}º</td>"
            f"<td><a class='tag' href='{link_ficha(r.equipamento)}' target='_self'>{_e(r.equipamento)}</a></td>"
            f"<td>{status_pill(r.classificacao_risco)}</td>"
            f"<td class='risco'>{risk_bar_html(r.risco_falha, r.classificacao_risco)}</td>"
            f"<td>{_e(r.criticidade)}</td><td class='nowrap'>{_e(r.prazo)}</td><td>{_e(r.area)}</td>"
            f"<td class='fatores'>{_e(r.fatores)}</td></tr>")
    _html(f"<div class='mai-tabela-wrap'><table class='mai-tabela'><thead>{cab}</thead>"
          f"<tbody>{''.join(linhas)}</tbody></table></div>")


def estado_vazio(filtrado: bool, texto: str | None = None) -> None:
    """Mensagem padrão quando não há dados para mostrar."""
    if texto is None:
        texto = ("Nenhum equipamento corresponde aos filtros escolhidos. Use “Limpar filtros” na barra lateral."
                 if filtrado else "Ainda não há dados. Rode o pipeline com `python main.py`.")
    st.info(texto, icon=":material/info:")


def espaco(altura: int = 32) -> None:
    _html(f"<div style='height:{int(altura)}px' aria-hidden='true'></div>")


__all__ = ["page_header", "cabecalho", "kpi_card", "kpi_grid", "faixa_kpis", "status_pill", "risk_bar",
           "risk_bar_html", "card", "grafico", "quadro_planta", "legenda_status", "bloco_acao", "escapar_md",
           "status_texto", "tabela", "nova_execucao", "CONFIG_PLOTLY", "pct", "link_ficha", "lista_acoes",
           "cartao_risco", "tabela_plano", "estado_vazio", "espaco"]
