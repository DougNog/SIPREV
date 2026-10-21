"""Smoke test do dashboard: abre cada página e confere que não há exceção.
Precisa do banco gerado pelo pipeline (python main.py)."""

import re

import pytest

from config.settings import DATABASE_FILE

pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

from src.dashboard.paginas import PAGINAS  # noqa: E402

pytestmark = pytest.mark.skipif(not DATABASE_FILE.exists(), reason="banco não gerado (rode python main.py)")

from pathlib import Path  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "src" / "dashboard" / "app.py")


@pytest.mark.parametrize("pagina", list(PAGINAS.keys()))
def test_pagina_abre_sem_erro(pagina):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["pagina_destino"] = pagina
    at.run()
    assert not at.exception, at.exception


def test_assistente_responde_pergunta():
    # no AppTest a página aberta não fica guardada na URL entre execuções, por isso
    # a pergunta vai junto da primeira execução (como o clique numa sugestão)
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["pagina_destino"] = "Assistente"
    at.session_state["pergunta_pendente"] = "Quais máquinas precisam de atenção?"
    at.run()
    assert not at.exception, at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "precisam de atenção" in textos


def test_filtro_global_por_area():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    at.sidebar.multiselect[0].set_value(["Embalagem"]).run()
    assert not at.exception, at.exception


def _texto(at) -> str:
    return " ".join(m.value for m in at.markdown)


def _data_referencia(at) -> list[str]:
    return re.findall(r"Dados até (\d{2}/\d{2}/\d{4})", _texto(at))


def test_data_de_referencia_nao_muda_com_filtro():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    antes = _data_referencia(at)
    at.sidebar.multiselect[0].set_value(["Tratamento de Água"]).run()
    assert not at.exception, at.exception
    depois = _data_referencia(at)
    assert antes and antes == depois


PAGINAS_TITULO = {"Modelo": "Modelo de machine learning", "Assistente": "Assistente de manutenção"}

CENARIOS_FILTRO = {
    "so_tratamento_de_agua": {0: ["Tratamento de Água"]},
    "so_criticidade_baixa": {2: ["Baixa"]},
    "combinacao_sem_equipamento": {0: ["Tratamento de Água"], 2: ["Alta"]},
}


@pytest.mark.parametrize("cenario", list(CENARIOS_FILTRO))
@pytest.mark.parametrize("pagina", list(PAGINAS.keys()))
def test_paginas_com_filtros(pagina, cenario):
    """Nenhuma página quebra com os filtros, e a data de referência não muda."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["pagina_destino"] = pagina
    at.run()
    antes = _data_referencia(at)
    for indice, valores in CENARIOS_FILTRO[cenario].items():
        at.sidebar.multiselect[indice].set_value(valores)
    at.session_state["pagina_destino"] = pagina
    at.run()
    titulo = PAGINAS_TITULO.get(pagina, pagina)
    assert any(f"<h1>{titulo}" in m.value for m in at.markdown), "não ficou na página pedida"
    assert not at.exception, at.exception
    assert antes and _data_referencia(at) == antes


def test_selecionar_todas_as_opcoes_equivale_a_sem_filtro():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    opcoes = at.sidebar.multiselect[2].options
    at.sidebar.multiselect[2].set_value(opcoes).run()
    assert not at.exception, at.exception
    assert "Filtros ativos" in _texto(at)  # o chip existe sempre...
    assert "mai-chip ativo reservado" in _texto(at)  # ...mas fica invisível: nenhum filtro de verdade
