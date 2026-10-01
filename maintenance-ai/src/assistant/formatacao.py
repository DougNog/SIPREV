"""
src/assistant/formatacao.py
==============================
Formatação de números no padrão brasileiro (1.234,56) usada pelo
assistente e pelo dashboard.
"""

import math


def _ok(valor) -> bool:
    try:
        return valor is not None and not math.isnan(float(valor))
    except (TypeError, ValueError):
        return False


def num(valor, casas: int = 0) -> str:
    """1234.5 -> '1.234,5' (casas decimais configuráveis)."""
    if not _ok(valor):
        return "N/D"
    texto = f"{float(valor):,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def brl(valor, casas: int = 2) -> str:
    """1234.5 -> 'R$ 1.234,50'."""
    if not _ok(valor):
        return "N/D"
    return f"R$ {num(valor, casas)}"


def brl_compacto(valor) -> str:
    """4484285 -> 'R$ 4,48 mi'; 353452 -> 'R$ 353,5 mil'."""
    if not _ok(valor):
        return "N/D"
    v = float(valor)
    if abs(v) >= 1_000_000:
        return f"R$ {num(v / 1_000_000, 2)} mi"
    if abs(v) >= 1_000:
        return f"R$ {num(v / 1_000, 0 if abs(v) >= 100_000 else 1)} mil"
    return brl(v)


def pct(valor, casas: int = 0) -> str:
    if not _ok(valor):
        return "N/D"
    return f"{num(valor, casas)}%"


def horas(valor, casas: int = 0) -> str:
    if not _ok(valor):
        return "N/D"
    return f"{num(valor, casas)} h"
