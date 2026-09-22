"""
tests/conftest.py
====================
Fixtures compartilhadas entre os testes. Garante que a raiz do projeto
está no sys.path para os imports `from src...` e `from config...` funcionarem.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import pytest


@pytest.fixture
def sample_processed_df() -> pd.DataFrame:
    """Pequeno dataset já 'limpo', no formato esperado após o preprocessing,
    para testar features, indicadores e treino sem depender do dataset
    sintético completo (mais rápido e determinístico).
    """
    import numpy as np

    rng = np.random.default_rng(0)
    n = 200
    equipamentos = ["P-101", "P-102", "M-201"]
    rows = []
    for i in range(n):
        equip = equipamentos[i % len(equipamentos)]
        falhou = int(rng.random() < 0.1)
        rows.append({
            "equipamento": equip,
            "data": pd.Timestamp("2024-01-01") + pd.Timedelta(days=i),
            "area": "Utilidades",
            "tipo_equipamento": "Bomba" if equip.startswith("P") else "Motor",
            "criticidade": "Média",
            "temperatura": rng.normal(55, 5),
            "vibracao": rng.normal(2.5, 0.5),
            "corrente": rng.normal(12, 2),
            "pressao": rng.normal(4.5, 0.5),
            "horas_operacao": float(i * 50),
            "dias_desde_ultima_manutencao": int(rng.integers(0, 200)),
            "numero_falhas_anteriores": int(rng.integers(0, 5)),
            "tipo_manutencao": "Corretiva" if falhou else "Preventiva",
            "componente": "Rolamento" if falhou else None,
            "tempo_parada": float(rng.uniform(1, 10)) if falhou else 0.0,
            "custo_manutencao": float(rng.uniform(500, 2000)),
            "falhou": falhou,
        })
    return pd.DataFrame(rows)
