"""Smoke test do dashboard: abre cada página e confere que não há exceção.
Precisa do banco gerado pelo pipeline (python main.py)."""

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
    at.session_state["pagina"] = pagina
    at.run()
    assert not at.exception, at.exception


def test_assistente_responde_pergunta():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["pagina"] = "Assistente"
    at.run()
    at.chat_input[0].set_value("Quais máquinas precisam de atenção?").run()
    assert not at.exception, at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "precisam de atenção" in textos


def test_filtro_global_por_area():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    at.sidebar.multiselect[0].set_value(["Embalagem"]).run()
    assert not at.exception, at.exception
