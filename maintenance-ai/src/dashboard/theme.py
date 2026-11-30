"""
src/dashboard/theme.py
=========================
Sistema visual do painel: cores, fontes, espaçamentos, o CSS da página e
o tema dos gráficos Plotly. Tudo que é "aparência" mora aqui, para que
todas as páginas usem sempre os mesmos valores.

Regras do sistema:
  - fundo claro e neutro; a cor forte é reservada ao STATUS do equipamento;
  - um status nunca aparece só pela cor: sempre há o nome escrito ao lado
    (bolinha colorida + texto, sem emojis);
  - tipos de manutenção têm cores próprias, que nunca repetem as de status;
  - espaçamentos em múltiplos de 8 px.

Os mesmos valores estão em .streamlit/config.toml (tema dos widgets nativos
do Streamlit). Se mudar uma cor aqui, mude lá também.
"""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

# ---------------------------------------------------------------------
# Cores
# ---------------------------------------------------------------------
FUNDO = "#F5F7FA"          # fundo da página
SUPERFICIE = "#FFFFFF"     # cards
SUPERFICIE_2 = "#F9FAFB"   # áreas internas (cabeçalho de tabela, trilhos)
BORDA = "#E4E7EC"
GRADE = "#EEF2F6"          # linhas de grade dos gráficos

TEXTO = "#101828"          # texto principal
TEXTO_2 = "#475467"        # texto secundário
TEXTO_APOIO = "#98A2B3"    # só para detalhes decorativos (baixo contraste)

PRIMARIA = "#2563EB"
PRIMARIA_FUNDO = "#EFF4FF"
PRIMARIA_BORDA = "#C7D7FE"

LATERAL = "#0F172A"        # barra lateral
LATERAL_ATIVO = "#1E293B"  # item ativo / hover na barra lateral
LATERAL_TEXTO = "#CBD5E1"
LATERAL_TEXTO_FORTE = "#F8FAFC"
LATERAL_APOIO = "#94A3B8"

# Status do equipamento: as ÚNICAS cores fortes do painel
STATUS_COLORS = {
    "Crítico": "#DC2626",
    "Alto risco": "#EA580C",
    "Atenção": "#CA8A04",
    "Normal": "#16A34A",
}
STATUS_FUNDO = {
    "Crítico": "#FEF2F2",
    "Alto risco": "#FFF7ED",
    "Atenção": "#FEFCE8",
    "Normal": "#F0FDF4",
}
# fundo das pílulas: a própria cor do status com 16% de opacidade
# (o mesmo nas pílulas HTML e nas tabelas)
STATUS_PILL_FUNDO = {s: c + "29" for s, c in STATUS_COLORS.items()}
ORDEM_STATUS = ["Crítico", "Alto risco", "Atenção", "Normal"]
LIMITES_RISCO = (30, 60, 80)  # Normal < 30 ≤ Atenção < 60 ≤ Alto risco < 80 ≤ Crítico

# Tipos de manutenção — nunca reaproveitam cores de status
COR_PREVENTIVA = "#2563EB"
COR_CORRETIVA = "#475569"
_CORES_OUTROS_TIPOS = ["#0D9488", "#14B8A6", "#5EEAD4"]

# ---------------------------------------------------------------------
# Tipografia e espaçamento
# ---------------------------------------------------------------------
FONTE_TITULO = "'Barlow Semi Condensed', 'Arial Narrow', 'Segoe UI', sans-serif"  # títulos e números
FONTE_TEXTO = "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"          # textos
URL_FONTES = ("https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@500;600;700"
              "&family=Inter:wght@400;500;600&display=swap")

ESPACO = 8         # unidade da grade de espaçamento (px)
RAIO = 12          # cantos dos cards (px)
SOMBRA = "0 1px 2px rgba(16, 24, 40, 0.06)"

# Nomes antigos, mantidos para o código que ainda os importa
TINTA = TEXTO
TINTA_2 = TEXTO_2
LINHA = BORDA
AZUL_PROCESSO = PRIMARIA
AZUL_CLARO = "#93C5FD"
COR_PRIMARIA = PRIMARIA


# ---------------------------------------------------------------------
# Funções de cor
# ---------------------------------------------------------------------
def cor_status(status: str) -> str:
    return STATUS_COLORS.get(status, TEXTO_APOIO)


def fundo_status(status: str) -> str:
    return STATUS_FUNDO.get(status, SUPERFICIE_2)


def cor_tipo_manutencao(tipo: str, outros: list[str] | None = None) -> str:
    """Cor fixa por tipo de manutenção. Tipos além de Preventiva/Corretiva
    (ex.: Inspeção de Rotina) usam tons de verde-azulado."""
    if tipo == "Preventiva":
        return COR_PREVENTIVA
    if tipo == "Corretiva":
        return COR_CORRETIVA
    i = outros.index(tipo) if outros and tipo in outros else 0
    return _CORES_OUTROS_TIPOS[i % len(_CORES_OUTROS_TIPOS)]


def badge_html(classificacao: str, grande: bool = False) -> str:
    """Compatibilidade: o selo de status agora é a pílula do sistema."""
    from src.dashboard.componentes import status_pill

    return status_pill(classificacao, grande=grande)


# ---------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------
# Os seletores usam os atributos estáveis do Streamlit (data-testid e as
# classes st-key-<key> que ele cria para containers com key).
CUSTOM_CSS = f"""
<style>
@import url('{URL_FONTES}');

:root {{
  --mai-fundo: {FUNDO}; --mai-superficie: {SUPERFICIE}; --mai-superficie-2: {SUPERFICIE_2};
  --mai-borda: {BORDA}; --mai-texto: {TEXTO}; --mai-texto-2: {TEXTO_2}; --mai-apoio: {TEXTO_APOIO};
  --mai-primaria: {PRIMARIA}; --mai-raio: {RAIO}px; --mai-sombra: {SOMBRA};
  --mai-fonte-titulo: {FONTE_TITULO}; --mai-fonte-texto: {FONTE_TEXTO};
}}

/* ---------- base ---------- */
.stApp {{ background: {FUNDO}; }}
[data-testid="stMainBlockContainer"] {{ padding: 32px 32px 64px; max-width: 1440px; }}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 {{
  font-family: {FONTE_TITULO}; color: {TEXTO}; letter-spacing: 0; }}
[data-testid="stMain"] h1 {{ font-size: 28px; font-weight: 600; line-height: 1.2; }}
[data-testid="stMain"] h2, [data-testid="stMain"] h3 {{ font-size: 18px; font-weight: 600; line-height: 1.3;
  padding: 8px 0 0; }}
.mai-num, .mai-kpi .valor, .mai-tile, [data-testid="stDataFrame"] {{ font-variant-numeric: tabular-nums; }}
[data-testid="stCaptionContainer"] {{ color: {TEXTO_2}; }}

/* rótulo pequeno em maiúsculas (padrão de todos os rótulos de indicador) */
.mai-rotulo {{ font-size: 12px; font-weight: 500; text-transform: uppercase; letter-spacing: .04em;
  color: {TEXTO_2}; line-height: 16px; }}

/* ---------- cabeçalho da página ---------- */
.mai-header {{ display: flex; align-items: flex-end; justify-content: space-between; gap: 16px;
  flex-wrap: wrap; padding-bottom: 16px; margin-bottom: 24px; border-bottom: 1px solid {BORDA}; }}
.mai-header-texto {{ min-width: 0; flex: 1 1 320px; }}
.mai-header h1 {{ margin: 0; padding: 0; }}
.mai-header p {{ margin: 4px 0 0; color: {TEXTO_2}; font-size: 14px; }}
.mai-chips {{ display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; align-items: center; }}
.mai-chip {{ display: inline-flex; align-items: center; gap: 6px; height: 24px; padding: 0 10px;
  border-radius: 999px; border: 1px solid {BORDA}; background: {SUPERFICIE}; color: {TEXTO_2};
  font-size: 12px; font-weight: 500; white-space: nowrap; }}
.mai-chip.ativo {{ background: {PRIMARIA_FUNDO}; border-color: {PRIMARIA_BORDA}; color: {PRIMARIA}; }}
.mai-chip.reservado {{ visibility: hidden; }}

/* ---------- indicadores (KPI) ---------- */
.mai-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 16px;
  margin: 0 0 24px; }}
.mai-kpi {{ position: relative; display: flex; flex-direction: column; gap: 4px; min-width: 0;
  background: {SUPERFICIE}; border: 1px solid {BORDA}; border-radius: {RAIO}px; box-shadow: {SOMBRA};
  padding: 16px 16px 16px 20px; container-type: inline-size; }}
.mai-kpi::before {{ content: ""; position: absolute; left: 0; top: 16px; bottom: 16px; width: 3px;
  border-radius: 0 3px 3px 0; background: var(--mai-acento, transparent); }}
.mai-kpi .mai-rotulo {{ display: flex; align-items: center; gap: 6px; }}
.mai-kpi .mai-rotulo i {{ flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--mai-acento); }}
.mai-kpi .valor {{ font-family: {FONTE_TITULO}; font-weight: 600; color: {TEXTO}; line-height: 1.15;
  font-size: clamp(20px, 16cqi, 28px); white-space: nowrap; }}
.mai-kpi .nota {{ font-size: 12px; line-height: 16px; color: {TEXTO_2}; }}
/* setinha "o que significa": abre a explicação por cima do conteúdo, sem mexer na altura dos cards */
.mai-kpi .mai-ajuda {{ margin-left: auto; }}
.mai-kpi .mai-ajuda summary {{ list-style: none; cursor: pointer; width: 22px; height: 22px; border-radius: 6px;
  display: grid; place-items: center; color: {TEXTO_2}; }}
.mai-kpi .mai-ajuda summary::-webkit-details-marker {{ display: none; }}
.mai-kpi .mai-ajuda summary::before {{ content: "▾"; font-size: 14px; line-height: 1; transition: transform .15s; }}
.mai-kpi .mai-ajuda[open] summary::before {{ transform: rotate(180deg); }}
.mai-kpi .mai-ajuda summary:hover, .mai-kpi .mai-ajuda summary:focus-visible {{ background: {BORDA}; color: {TEXTO}; }}
.mai-kpi:has(.mai-ajuda[open]) {{ z-index: 5; }}
.mai-kpi .mai-ajuda .texto {{ position: absolute; left: -1px; right: -1px; top: calc(100% - 4px); z-index: 5;
  background: {SUPERFICIE}; border: 1px solid {BORDA}; border-radius: 0 0 {RAIO}px {RAIO}px; box-shadow: {SOMBRA};
  padding: 10px 16px 12px 20px; font-size: 13px; line-height: 18px; color: {TEXTO}; white-space: normal;
  text-transform: none; letter-spacing: normal; font-weight: 400; }}

/* ---------- pílula de status ---------- */
.mai-pill {{ display: inline-flex; align-items: center; gap: 6px; height: 22px; padding: 0 10px 0 8px;
  border-radius: 999px; font-size: 12px; font-weight: 600; color: {TEXTO}; white-space: nowrap;
  background: var(--mai-pill-fundo); vertical-align: middle; line-height: 1; }}
.mai-pill i {{ flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--mai-pill-cor); }}
.mai-pill.grande {{ height: 28px; font-size: 14px; padding: 0 12px 0 10px; }}
.mai-pill.grande i {{ width: 10px; height: 10px; }}

/* ---------- barra de risco ---------- */
.mai-riskbar {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
.mai-riskbar .trilho {{ position: relative; flex: 1; height: 6px; border-radius: 999px; background: {GRADE};
  overflow: hidden; }}
.mai-riskbar .trilho .preench {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; }}
.mai-riskbar .trilho .marca {{ position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px;
  background: {SUPERFICIE}; }}
.mai-riskbar .valor {{ font-family: {FONTE_TITULO}; font-weight: 600; font-size: 14px; color: {TEXTO};
  min-width: 24px; text-align: right; font-variant-numeric: tabular-nums; }}
.mai-riskbar.grande .trilho {{ height: 10px; }}
.mai-riskbar-escala {{ position: relative; height: 16px; margin: 4px 32px 0 0; font-size: 11px; color: {TEXTO_2}; }}
.mai-riskbar-escala span {{ position: absolute; transform: translateX(-50%); font-variant-numeric: tabular-nums; }}

/* ---------- cards (containers com key mai-card-*) ---------- */
[class*="st-key-mai-card"] {{ background: {SUPERFICIE}; border: 1px solid {BORDA} !important;
  border-radius: {RAIO}px !important; box-shadow: {SOMBRA}; padding: 20px !important; gap: 12px; }}
.mai-card-cab {{ display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; }}
.mai-card-titulo {{ font-family: {FONTE_TITULO}; font-size: 17px; font-weight: 600; color: {TEXTO};
  line-height: 1.3; margin: 0; }}
.mai-card-sub {{ font-size: 12px; color: {TEXTO_2}; line-height: 16px; margin-top: 2px; }}
/* cards lado a lado ficam com a mesma altura */
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [class*="st-key-mai-card"]) {{ align-items: stretch; }}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [class*="st-key-mai-card"])
  > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-mai-card"]) {{ flex: 1 1 auto; }}
[data-testid="stColumn"] [class*="st-key-mai-card"] {{ height: 100%; }}

/* ---------- quadro da planta ---------- */
.mai-quadro {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 8px; }}
.mai-area {{ background: {SUPERFICIE}; border: 1px solid {BORDA}; border-radius: {RAIO}px; box-shadow: {SOMBRA};
  padding: 16px; min-width: 0; }}
.mai-area-cab {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }}
.mai-area h4 {{ font-family: {FONTE_TITULO}; font-size: 16px; font-weight: 600; color: {TEXTO}; margin: 0; padding: 0; }}
.mai-conts {{ display: inline-flex; gap: 8px; }}
.mai-cont, .mai-leg {{ display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: {TEXTO_2};
  font-variant-numeric: tabular-nums; white-space: nowrap; }}
.mai-cont i, .mai-leg i {{ flex: none; width: 8px; height: 8px; border-radius: 50%; }}
.mai-tile {{ display: block; text-decoration: none !important; border-radius: 8px; padding: 10px 12px;
  margin-top: 8px; border: 1px solid {BORDA}; border-left: 4px solid; color: {TEXTO} !important;
  background: {SUPERFICIE}; transition: background-color .12s ease; }}
.mai-tile:hover {{ background: {SUPERFICIE_2}; }}
.mai-tile:focus-visible {{ outline: 2px solid {PRIMARIA}; outline-offset: 2px; }}
.mai-tile .linha1 {{ display: flex; align-items: center; justify-content: space-between; gap: 4px 8px; flex-wrap: wrap; }}
.mai-tile .tag {{ font-family: {FONTE_TITULO}; font-size: 20px; font-weight: 700; line-height: 1.1; white-space: nowrap; }}
.mai-tile .info {{ font-size: 12px; color: {TEXTO_2}; margin-top: 6px; line-height: 16px; }}
.mai-tile .mai-riskbar {{ margin-top: 8px; }}
.mai-legenda {{ display: flex; gap: 8px 16px; flex-wrap: wrap; align-items: center; color: {TEXTO_2};
  font-size: 12px; margin: 8px 0 24px; }}

/* ---------- blocos de ação ---------- */
.mai-acao {{ background: {SUPERFICIE}; border: 1px solid {BORDA}; border-left: 4px solid {PRIMARIA};
  border-radius: 8px; padding: 12px 16px; margin-bottom: 8px; font-size: 14px; line-height: 1.5; }}
.mai-acao.urgente {{ border-left-color: {STATUS_COLORS['Crítico']}; }}

/* ---------- ficha do equipamento ---------- */
.mai-ficha-tag {{ font-family: {FONTE_TITULO}; font-size: 44px; font-weight: 700; line-height: 1; color: {TEXTO}; }}
.mai-ficha-sub {{ color: {TEXTO_2}; margin-top: 8px; font-size: 14px; }}

/* ---------- gráficos e tabelas ---------- */
[data-testid="stPlotlyChart"] {{ background: transparent; }}
[data-testid="stExpander"] details {{ background: {SUPERFICIE}; border-radius: {RAIO}px; }}

/* ---------- barra lateral ---------- */
section[data-testid="stSidebar"] .mai-marca {{ font-family: {FONTE_TITULO}; font-size: 22px; font-weight: 700;
  color: {LATERAL_TEXTO_FORTE}; line-height: 1.1; }}
section[data-testid="stSidebar"] .mai-marca-sub {{ color: {LATERAL_APOIO}; font-size: 12px; margin: 2px 0 8px; }}
section[data-testid="stSidebar"] .mai-secao-lateral {{ font-size: 12px; font-weight: 500; text-transform: uppercase;
  letter-spacing: .04em; color: {LATERAL_APOIO}; margin: 4px 0 8px; }}
section[data-testid="stSidebar"] .mai-alerta-lateral {{ display: flex; align-items: center; gap: 8px;
  padding: 8px 10px; margin: 4px 0; border-radius: 8px; background: {LATERAL_ATIVO}; color: {LATERAL_TEXTO};
  font-size: 13px; line-height: 18px; }}
section[data-testid="stSidebar"] .mai-alerta-lateral i {{ flex: none; width: 8px; height: 8px; border-radius: 50%; }}
section[data-testid="stSidebar"] .mai-alerta-lateral b {{ color: {LATERAL_TEXTO_FORTE}; white-space: nowrap;
  font-family: {FONTE_TITULO}; font-size: 15px; font-weight: 600; }}
section[data-testid="stSidebar"] .mai-alerta-lateral .prazo {{ margin-left: auto; white-space: nowrap; color: {LATERAL_APOIO};
  font-size: 12px; }}

/* ---------- chat ---------- */
div[data-testid="stChatMessage"] {{ background: {SUPERFICIE}; border: 1px solid {BORDA}; border-radius: {RAIO}px; }}
.mai-modo {{ display: inline-flex; align-items: center; gap: 6px; height: 24px; padding: 0 10px; border-radius: 999px;
  font-size: 12px; font-weight: 600; border: 1px solid {PRIMARIA_BORDA}; color: {PRIMARIA}; background: {PRIMARIA_FUNDO}; }}
.mai-modo.local {{ border-color: {BORDA}; color: {TEXTO_2}; background: {SUPERFICIE}; }}

/* ---------- menu de páginas (barra lateral) ---------- */
.st-key-mai-nav {{ gap: 2px; margin: 8px 0 0; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"] a[data-testid="stPageLink-NavLink"] {{
  border-radius: 8px; padding: 6px 10px; margin: 0; background: transparent; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"] a[data-testid="stPageLink-NavLink"]:hover {{
  background: {LATERAL_ATIVO}; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"] a p {{ color: {LATERAL_TEXTO}; font-size: 14px; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"] [data-testid="stIconMaterial"] {{ color: {LATERAL_APOIO}; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"][class*="-ativo"] a[data-testid="stPageLink-NavLink"] {{
  background: {LATERAL_ATIVO}; box-shadow: inset 3px 0 0 {PRIMARIA}; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"][class*="-ativo"] a p {{ color: {LATERAL_TEXTO_FORTE}; font-weight: 600; }}
section[data-testid="stSidebar"] [class*="st-key-mai-nav-"][class*="-ativo"] [data-testid="stIconMaterial"] {{ color: #93C5FD; }}

/* "Select all" do filtro, em português */
[role="option"][data-key="__select_all__"] [data-item-hl] {{ font-size: 0; }}
[role="option"][data-key="__select_all__"] [data-item-hl]::after {{ content: "Selecionar todos"; font-size: 14px; }}

/* lista lateral "Precisa de ação" com link para a ficha */
section[data-testid="stSidebar"] a.mai-alerta-lateral {{ text-decoration: none; }}
section[data-testid="stSidebar"] a.mai-alerta-lateral:hover {{ background: #273449; }}

/* ---------- onde agir primeiro ---------- */
.mai-acoes {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 8px; }}
.mai-acao-linha {{ background: {SUPERFICIE}; border: 1px solid {BORDA}; border-left: 4px solid var(--mai-acento);
  border-radius: 8px; padding: 12px 16px; box-shadow: {SOMBRA}; }}
.mai-acao-linha .topo {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
.mai-acao-linha .pos {{ font-size: 12px; color: {TEXTO_2}; font-variant-numeric: tabular-nums; min-width: 20px; }}
.mai-acao-linha .tag, .mai-tabela .tag {{ font-family: {FONTE_TITULO}; font-size: 18px; font-weight: 700; color: {TEXTO};
  text-decoration: none; white-space: nowrap; }}
.mai-acao-linha .tag:hover, .mai-tabela .tag:hover {{ color: {PRIMARIA}; text-decoration: underline; }}
.mai-acao-linha .prazo {{ margin-left: auto; font-size: 13px; font-weight: 600; color: {TEXTO}; white-space: nowrap; }}
.mai-acao-linha .texto {{ margin-top: 6px; font-size: 14px; line-height: 1.5; color: {TEXTO}; }}
.mai-acao-linha details {{ margin-top: 4px; font-size: 13px; color: {TEXTO_2}; }}
.mai-acao-linha summary {{ cursor: pointer; color: {PRIMARIA}; font-weight: 500; width: fit-content; }}
.mai-acao-linha details ul {{ margin: 6px 0 0 18px; padding: 0; }}
.mai-acao-linha details li {{ margin: 2px 0; color: {TEXTO}; }}

/* ---------- índice de risco grande (ficha) ---------- */
.mai-risco-grande .linha {{ display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }}
.mai-risco-grande .numero {{ font-family: {FONTE_TITULO}; font-size: 56px; font-weight: 700; line-height: 1;
  font-variant-numeric: tabular-nums; }}
.mai-risco-grande .de {{ font-size: 16px; color: {TEXTO_2}; margin-right: 8px; }}
.mai-risco-grande .mai-riskbar-escala {{ margin: 4px 0 12px; }}

/* ---------- tabela do plano ---------- */
.mai-tabela-wrap {{ width: 100%; }}
.mai-tabela {{ width: 100%; border-collapse: collapse; font-size: 13px; color: {TEXTO}; }}
.mai-tabela th {{ text-align: left; font-size: 12px; font-weight: 500; text-transform: uppercase; letter-spacing: .04em;
  color: {TEXTO_2}; padding: 0 8px 8px; border-bottom: 1px solid {BORDA}; white-space: nowrap; }}
.mai-tabela th, .mai-tabela td {{ border: none; background: transparent; }}
.mai-tabela td {{ padding: 8px; border-bottom: 1px solid {GRADE}; vertical-align: middle; line-height: 1.4; }}
.mai-tabela tr:last-child td {{ border-bottom: none; }}
.mai-tabela tbody tr:hover td {{ background: {SUPERFICIE_2}; }}
.mai-tabela .num {{ color: {TEXTO_2}; font-variant-numeric: tabular-nums; width: 32px; }}
.mai-tabela .risco {{ min-width: 120px; width: 18%; }}
.mai-tabela .nowrap {{ white-space: nowrap; }}
.mai-tabela .fatores {{ color: {TEXTO_2}; min-width: 160px; }}
.mai-tabela .tag {{ font-size: 15px; }}

/* sugestões do assistente (pílulas que quebram linha) */
[data-testid="stButtonGroup"] button p {{ white-space: normal; text-align: left; }}

@media (prefers-reduced-motion: reduce) {{ .mai-tile {{ transition: none; }} }}
</style>
"""

# ---------------------------------------------------------------------
# Tema dos gráficos Plotly
# ---------------------------------------------------------------------
# Fundo transparente (o card dá o fundo), grade clara, sem linha do zero,
# legenda horizontal no topo, números no formato brasileiro (1.234,5).
_FONTE_PLOTLY_TEXTO = "Inter, Segoe UI, sans-serif"
_FONTE_PLOTLY_TITULO = "Barlow Semi Condensed, Arial Narrow, Segoe UI, sans-serif"
_EIXO = dict(gridcolor=GRADE, zeroline=False, showline=False, linecolor=BORDA,
             ticks="outside", ticklen=4, tickcolor="rgba(0,0,0,0)",  # afasta os rótulos do gráfico
             tickfont=dict(size=12, color=TEXTO_2), title=dict(font=dict(size=12, color=TEXTO_2), standoff=8),
             automargin=True)

pio.templates["maintenance_ai"] = go.layout.Template(
    layout=go.Layout(
        font=dict(family=_FONTE_PLOTLY_TEXTO, size=12, color=TEXTO_2),
        title=dict(font=dict(family=_FONTE_PLOTLY_TITULO, size=16, color=TEXTO), x=0, xanchor="left",
                   automargin=True, yref="paper", pad=dict(b=8)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=[PRIMARIA, "#0D9488", COR_CORRETIVA, AZUL_CLARO, "#5EEAD4", "#94A3B8"],
        xaxis=_EIXO,
        yaxis=_EIXO,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text="", traceorder="normal",
                    font=dict(size=12, color=TEXTO_2), bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=8, r=8, t=8, b=8),
        hoverlabel=dict(bgcolor=SUPERFICIE, bordercolor=BORDA, font=dict(family=_FONTE_PLOTLY_TEXTO, size=12, color=TEXTO)),
        separators=",.",
        bargap=0.3,
    )
)
pio.templates.default = "maintenance_ai"


def aplicar_tema(fig: go.Figure) -> go.Figure:
    """Aplica o tema do painel ao gráfico.

    Não dá para confiar só no pio.templates.default: o Streamlit troca o
    padrão para o tema dele na primeira vez que desenha um gráfico. E, na
    tela, ele preenche fundo e fonte com as cores dele quando esses campos
    não estão no próprio layout (ignora o que vem do template). Por isso
    todo gráfico passa por aqui antes de ir para a tela."""
    fig.update_layout(template=pio.templates["maintenance_ai"])
    if fig.layout.paper_bgcolor is None:
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)")
    if fig.layout.plot_bgcolor is None:
        fig.update_layout(plot_bgcolor="rgba(0,0,0,0)")
    fonte = {k: v for k, v in (("family", _FONTE_PLOTLY_TEXTO), ("color", TEXTO_2), ("size", 12))
             if getattr(fig.layout.font, k) is None}
    if fonte:
        fig.update_layout(font=fonte)
    return fig


# barra de ferramentas dos gráficos: sem logo e sem botões pouco úteis
CONFIG_PLOTLY = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}
