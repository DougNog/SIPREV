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
    """4484285 -> 'R$ 4,48 mi'; 353452 -> 'R$ 353 mil'; 45200 -> 'R$ 45,2 mil'."""
    if not _ok(valor):
        return "N/D"
    v = float(valor)
    if abs(v) >= 1_000_000:
        return f"R$ {num(v / 1_000_000, 2)} mi"
    if abs(v) >= 1_000:
        return f"R$ {num(v / 1_000, 0 if abs(v) >= 100_000 else 1)} mil"
    return brl(v)


def indice(valor) -> str:
    """Índice de risco do modelo (0–100), sem '%': 83.8 -> '84'.
    Não é probabilidade, por isso nunca leva o símbolo de porcentagem."""
    if not _ok(valor):
        return "N/D"
    return num(valor, 0)


def pct(valor, casas: int = 0) -> str:
    if not _ok(valor):
        return "N/D"
    return f"{num(valor, casas)}%"


def horas(valor, casas: int = 0) -> str:
    if not _ok(valor):
        return "N/D"
    return f"{num(valor, casas)} h"


def pct_100(valores, casas: int = 0) -> list[str]:
    """Percentuais arredondados que SEMPRE somam 100 (método do maior resto).

    Ex.: [52.4, 26.0, 21.6] -> ['52%', '26%', '22%'].
    Sem isso, arredondar cada parte separadamente pode dar 99% ou 101%.
    """
    valores = [float(v) if _ok(v) else 0.0 for v in valores]
    total = sum(valores)
    if total <= 0:
        return [pct(0, casas) for _ in valores]
    escala = 10 ** casas
    brutos = [v / total * 100 * escala for v in valores]
    inteiros = [math.floor(b) for b in brutos]
    falta = round(100 * escala - sum(inteiros))
    for i in sorted(range(len(brutos)), key=lambda i: brutos[i] - inteiros[i], reverse=True)[:falta]:
        inteiros[i] += 1
    return [pct(i / escala, casas) for i in inteiros]
