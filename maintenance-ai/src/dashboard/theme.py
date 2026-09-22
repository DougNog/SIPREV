"""
src/dashboard/theme.py
=========================
Paleta visual centralizada do dashboard — cores validadas para
contraste e distinção sob daltonismo (não são cores escolhidas "no
olho"). Usada pelo CSS customizado, pelos gráficos e pelos badges de
risco, para que a mesma cor sempre signifique a mesma coisa em todo o
dashboard.

Um status NUNCA é representado só pela cor — sempre vem acompanhado de
um ícone e do nome por escrito (badge, gráfico com rótulo, etc.), para
funcionar também para quem não distingue bem cores.
"""

# Paleta de status (fixa — não muda com o tema claro/escuro)
STATUS_COLORS = {
    "Normal": "#0ca30c",
    "Atenção": "#fab219",
    "Alto risco": "#ec835a",
    "Crítico": "#d03b3b",
}

STATUS_ICONS = {
    "Normal": "✅",
    "Atenção": "⚠️",
    "Alto risco": "🔶",
    "Crítico": "🔴",
}

# Cor de destaque (mesma do tema em .streamlit/config.toml)
COR_PRIMARIA = "#2a78d6"

# Tons de superfície/tinta (claro e escuro), para o CSS customizado
SUPERFICIE_CLARA = "#fcfcfb"
SUPERFICIE_ESCURA = "#1a1a19"
TINTA_PRIMARIA_CLARA = "#0b0b0b"
TINTA_PRIMARIA_ESCURA = "#ffffff"
TINTA_SECUNDARIA_CLARA = "#52514e"
TINTA_SECUNDARIA_ESCURA = "#c3c2b7"
BORDA_CLARA = "rgba(11,11,11,0.10)"
BORDA_ESCURA = "rgba(255,255,255,0.10)"


def badge_html(classificacao: str) -> str:
    """Badge de status com ícone + cor + texto (nunca só a cor)."""
    cor = STATUS_COLORS.get(classificacao, "#898781")
    icone = STATUS_ICONS.get(classificacao, "•")
    return (
        f"<span style='background-color:{cor};color:white;padding:3px 12px;"
        f"border-radius:12px;font-size:13px;font-weight:600;white-space:nowrap'>"
        f"{icone} {classificacao}</span>"
    )


CUSTOM_CSS = f"""
<style>
/* Cards de métrica (st.metric) */
div[data-testid="stMetric"] {{
    background-color: {SUPERFICIE_CLARA};
    border: 1px solid {BORDA_CLARA};
    border-radius: 10px;
    padding: 14px 16px 10px 16px;
    box-shadow: 0 1px 2px rgba(11,11,11,0.04);
}}
div[data-testid="stMetricLabel"] {{
    font-size: 13px;
    color: {TINTA_SECUNDARIA_CLARA};
}}

/* Cabeçalhos de página com friso de destaque */
h1, h2 {{
    border-bottom: 3px solid {COR_PRIMARIA};
    padding-bottom: 6px;
}}

/* Containers com borda (usados nos cards de equipamento) */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 10px !important;
}}

/* Título da sidebar */
section[data-testid="stSidebar"] h1 {{
    border-bottom: none;
}}

@media (prefers-color-scheme: dark) {{
    div[data-testid="stMetric"] {{
        background-color: {SUPERFICIE_ESCURA};
        border: 1px solid {BORDA_ESCURA};
    }}
    div[data-testid="stMetricLabel"] {{
        color: {TINTA_SECUNDARIA_ESCURA};
    }}
}}
</style>
"""
