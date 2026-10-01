"""
src/assistant/resposta.py
============================
Estrutura de resposta do assistente, independente da interface.

O dashboard usa `texto` (markdown), `tabela` (DataFrame opcional),
`grafico` (especificação simples, desenhada pela interface) e
`sugestoes` (próximas perguntas sugeridas).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class Grafico:
    tipo: str                 # "barra", "barra_h", "linha"
    dados: pd.DataFrame
    x: str
    y: str
    titulo: str = ""
    cor: str | None = None    # coluna usada para colorir (ex.: classificacao_risco)
    unidade: str = ""


@dataclass
class Resposta:
    texto: str
    tabela: pd.DataFrame | None = None
    grafico: Grafico | None = None
    sugestoes: list[str] = field(default_factory=list)
    intencao: str = ""
    fonte: str = "local"       # "local" ou "ia"
    contexto: dict = field(default_factory=dict)

    def __str__(self) -> str:  # compatibilidade com quem espera texto
        return self.texto
