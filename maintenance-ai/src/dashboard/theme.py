"""
src/dashboard/theme.py
=========================
Identidade visual do dashboard.

Princípio (inspirado na norma ISA-101 de IHM de alto desempenho, usada
em salas de controle industriais): a interface é neutra — cinzas e o
azul de processo — e a cor forte aparece SÓ quando há anormalidade.
Assim o olho vai direto para o equipamento que precisa de ação.

Um status nunca é mostrado só pela cor: sempre há ícone e nome escrito.
"""

import plotly.graph_objects as go
import plotly.io as pio

# ---------------------------------------------------------------------
# Tokens
# ---------------------------------------------------------------------
FUNDO = "#EEF1F4"          # cinza aço claro
SUPERFICIE = "#FFFFFF"
TINTA = "#14212B"          # azul-ardósia escuro
TINTA_2 = "#5B6B78"        # texto secundário
LINHA = "#D5DCE2"          # bordas e grades
AZUL_PROCESSO = "#0F5C8C"  # destaque (cor de tubulação de processo)
AZUL_CLARO = "#8DB6D1"
LATERAL = "#16232E"        # barra lateral (moldura da IHM)

STATUS_COLORS = {
    "Normal": "#8A99A6",       # neutro de propósito: normal não chama atenção
    "Atenção": "#D99A00",
    "Alto risco": "#E0611F",
    "Crítico": "#C62828",
}
STATUS_FUNDO = {
    "Normal": "#F4F6F8",
    "Atenção": "#FFF6DB",
    "Alto risco": "#FDE9DD",
    "Crítico": "#FBE3E3",
}
STATUS_ICONS = {"Normal": "✓", "Atenção": "⚠️", "Alto risco": "🔶", "Crítico": "🔴"}
ORDEM_STATUS = ["Crítico", "Alto risco", "Atenção", "Normal"]

COR_CORRETIVA = "#C2410C"
COR_PREVENTIVA = AZUL_PROCESSO

FONTE_TITULO = "'Barlow Semi Condensed', 'Arial Narrow', sans-serif"
FONTE_TEXTO = "'Barlow', 'Segoe UI', system-ui, sans-serif"

# compatibilidade com o código antigo
COR_PRIMARIA = AZUL_PROCESSO


def badge_html(classificacao: str, grande: bool = False) -> str:
    cor = STATUS_COLORS.get(classificacao, TINTA_2)
    fundo = STATUS_FUNDO.get(classificacao, "#F4F6F8")
    icone = STATUS_ICONS.get(classificacao, "•")
    tamanho = "15px" if grande else "13px"
    return (
        f"<span class='mai-badge' style='color:{cor};background:{fundo};border-color:{cor};font-size:{tamanho}'>"
        f"{icone} {classificacao}</span>"
    )


# ---------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------
CUSTOM_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Semi+Condensed:wght@500;600;700&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea {{
    font-family: {FONTE_TEXTO};
}}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1400px; }}
h1, h2, h3 {{ font-family: {FONTE_TITULO}; color: {TINTA}; letter-spacing: 0; }}
h1 {{ font-size: 2.1rem; font-weight: 700; margin-bottom: 0; }}
h2 {{ font-size: 1.45rem; font-weight: 600; }}
h3 {{ font-size: 1.15rem; font-weight: 600; }}

/* cabeçalho da página */
.mai-cabecalho {{ display:flex; align-items:flex-end; justify-content:space-between; gap:16px;
    border-bottom: 2px solid {TINTA}; padding-bottom: 10px; margin-bottom: 22px; flex-wrap: wrap; }}
.mai-cabecalho h1 {{ margin:0; padding:0; line-height:1.05; }}
.mai-cabecalho p {{ margin:4px 0 0 0; color:{TINTA_2}; font-size:0.95rem; }}
.mai-ref {{ color:{TINTA_2}; font-size:0.85rem; text-align:right; }}

/* faixa de indicadores: uma régua contínua, não cards soltos */
.mai-faixa {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
    background:{SUPERFICIE}; border:1px solid {LINHA}; border-radius:6px; margin-bottom: 22px; }}
.mai-kpi {{ padding: 12px 16px; border-right:1px solid {LINHA}; }}
.mai-kpi:last-child {{ border-right:none; }}
.mai-kpi .rotulo {{ color:{TINTA_2}; font-size:0.82rem; }}
.mai-kpi .valor {{ font-family:{FONTE_TITULO}; font-size:1.5rem; white-space:nowrap; font-weight:600; color:{TINTA}; line-height:1.2; }}
.mai-kpi .nota {{ color:{TINTA_2}; font-size:0.78rem; }}
.mai-kpi.alerta .valor {{ color:{STATUS_COLORS['Alto risco']}; }}

/* quadro da planta (andon) */
.mai-quadro {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap:14px; margin-bottom: 8px; }}
.mai-area {{ background:{SUPERFICIE}; border:1px solid {LINHA}; border-radius:6px; padding:10px 10px 12px; }}
.mai-area h4 {{ font-family:{FONTE_TITULO}; font-size:0.98rem; font-weight:600; color:{TINTA_2};
    margin:0 0 8px 2px; padding:0; }}
.mai-tile {{ display:block; text-decoration:none !important; border-radius:4px; padding:8px 10px 9px;
    margin-top:8px; border-left:6px solid; color:{TINTA} !important; transition: transform .08s ease; }}
.mai-tile:hover {{ transform: translateX(2px); }}
.mai-tile:focus-visible {{ outline: 3px solid {AZUL_PROCESSO}; outline-offset: 2px; }}
.mai-tile .tag {{ font-family:{FONTE_TITULO}; font-size:1.5rem; font-weight:700; line-height:1; }}
.mai-tile .risco {{ float:right; font-family:{FONTE_TITULO}; font-size:1.5rem; font-weight:600; line-height:1; }}
.mai-tile .info {{ font-size:0.8rem; color:{TINTA_2}; margin-top:3px; }}
.mai-legenda {{ display:flex; gap:18px; flex-wrap:wrap; color:{TINTA_2}; font-size:0.85rem; margin: 2px 0 24px; }}
.mai-legenda span b {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:6px; }}

/* badge de status */
.mai-badge {{ display:inline-block; border:1px solid; border-radius:4px; padding:2px 9px;
    font-weight:600; white-space:nowrap; }}

/* ficha do equipamento */
.mai-ficha-tag {{ font-family:{FONTE_TITULO}; font-size:3.2rem; font-weight:700; line-height:1; color:{TINTA}; }}
.mai-ficha-sub {{ color:{TINTA_2}; margin-top:6px; }}
.mai-acao {{ border-left:4px solid {AZUL_PROCESSO}; background:{SUPERFICIE}; padding:10px 14px; margin-bottom:8px;
    border-radius:0 4px 4px 0; }}
.mai-acao.urgente {{ border-left-color:{STATUS_COLORS['Crítico']}; }}

/* containers com borda e gráficos */
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:6px !important; background:{SUPERFICIE}; }}
div[data-testid="stPlotlyChart"] {{ background:{SUPERFICIE}; border:1px solid {LINHA}; border-radius:6px; overflow:hidden; }}

/* barra lateral */
section[data-testid="stSidebar"] .mai-marca {{ font-family:{FONTE_TITULO}; font-size:1.55rem; font-weight:700;
    color:#FFFFFF; line-height:1.1; }}
section[data-testid="stSidebar"] .mai-marca-sub {{ color:#9FB1BF; font-size:0.85rem; margin-bottom:6px; }}
section[data-testid="stSidebar"] .mai-alerta-lateral {{ border-left:4px solid; padding:6px 10px; margin:6px 0;
    background:rgba(255,255,255,0.05); color:#E8EEF2; font-size:0.9rem; border-radius:0 4px 4px 0; }}

/* chat */
div[data-testid="stChatMessage"] {{ background:{SUPERFICIE}; border:1px solid {LINHA}; border-radius:6px; }}
.mai-modo {{ display:inline-block; padding:3px 10px; border-radius:4px; font-size:0.85rem; font-weight:600;
    border:1px solid {AZUL_PROCESSO}; color:{AZUL_PROCESSO}; background:#E6F0F7; }}
.mai-modo.local {{ border-color:{TINTA_2}; color:{TINTA_2}; background:#F4F6F8; }}

@media (prefers-reduced-motion: reduce) {{ .mai-tile {{ transition:none; }} .mai-tile:hover {{ transform:none; }} }}
</style>
"""

# ---------------------------------------------------------------------
# Tema dos gráficos Plotly
# ---------------------------------------------------------------------
pio.templates["maintenance_ai"] = go.layout.Template(
    layout=go.Layout(
        font=dict(family="Barlow, Segoe UI, sans-serif", size=13, color=TINTA),
        title=dict(font=dict(family="Barlow Semi Condensed, Arial Narrow, sans-serif", size=17, color=TINTA), x=0.01, xanchor="left"),
        paper_bgcolor=SUPERFICIE,
        plot_bgcolor=SUPERFICIE,
        colorway=[AZUL_PROCESSO, "#5C8FB3", COR_CORRETIVA, "#8A99A6", "#2F6F4F", "#7A5C99"],
        xaxis=dict(gridcolor="#EDF0F3", linecolor=LINHA, zerolinecolor=LINHA, tickfont=dict(color=TINTA_2), automargin=True),
        yaxis=dict(gridcolor="#EDF0F3", linecolor=LINHA, zerolinecolor=LINHA, tickfont=dict(color=TINTA_2), automargin=True),
        legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="left", x=0, font=dict(color=TINTA_2)),
        margin=dict(l=10, r=16, t=52, b=40),
        hoverlabel=dict(bgcolor=SUPERFICIE, bordercolor=LINHA, font=dict(color=TINTA)),
        separators=",.",
    )
)
pio.templates.default = "maintenance_ai"
