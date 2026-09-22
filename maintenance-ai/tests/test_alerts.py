import pandas as pd

from src.prediction.alerts import calcular_prioridade, generate_alerts, nivel_do_alerta


def test_nivel_do_alerta_thresholds():
    assert nivel_do_alerta(10) is None
    assert nivel_do_alerta(45) == "ATENÇÃO"
    assert nivel_do_alerta(70) == "ALTO"
    assert nivel_do_alerta(95) == "CRÍTICO"


def test_calcular_prioridade_soma_criticidade():
    baixa = calcular_prioridade(50, "Baixa")
    alta = calcular_prioridade(50, "Alta")
    assert alta > baixa  # mesma probabilidade, criticidade maior -> prioridade maior


def test_generate_alerts_skips_low_risk():
    df = pd.DataFrame([
        {"equipamento": "P-101", "area": "A", "risco_falha": 10, "criticidade": "Alta", "principais_fatores": "x"},
        {"equipamento": "P-102", "area": "A", "risco_falha": 85, "criticidade": "Alta", "principais_fatores": "y"},
    ])
    alertas = generate_alerts(df)
    assert len(alertas) == 1
    assert alertas.iloc[0]["equipamento"] == "P-102"
    assert alertas.iloc[0]["nivel"] == "CRÍTICO"


def test_generate_alerts_sorted_by_priority_desc():
    df = pd.DataFrame([
        {"equipamento": "A", "area": "X", "risco_falha": 65, "criticidade": "Baixa", "principais_fatores": ""},
        {"equipamento": "B", "area": "X", "risco_falha": 65, "criticidade": "Alta", "principais_fatores": ""},
    ])
    alertas = generate_alerts(df)
    assert alertas.iloc[0]["equipamento"] == "B"  # criticidade Alta -> prioridade maior
