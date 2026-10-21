"""Testes das regras de cálculo usadas no painel e no assistente:
prioridade única, custos por tipo, MTBF/MTTR da planta e modelo em uso."""

import json

import pandas as pd
import pytest

from src.assistant import AssistenteLocal
from src.assistant.base import BaseConhecimento
from src.assistant.formatacao import pct_100


@pytest.fixture
def dados():
    equipamentos = pd.DataFrame([
        {"equipamento": "A-1", "tipo_equipamento": "Bomba", "area": "Utilidades", "criticidade": "Média"},
        {"equipamento": "B-2", "tipo_equipamento": "Motor", "area": "Utilidades", "criticidade": "Alta"},
        {"equipamento": "C-3", "tipo_equipamento": "Bomba", "area": "Embalagem", "criticidade": "Baixa"},
    ])
    # histórico consistente: 3 tipos de manutenção, inclusive "Inspeção de Rotina"
    linhas = []
    for tag, n_falhas in [("A-1", 4), ("B-2", 2), ("C-3", 1)]:
        datas = pd.date_range("2025-01-01", periods=10, freq="10D")
        for i, d in enumerate(datas):
            if i < n_falhas:
                tipo, custo, parada, falhou = "Corretiva", 1000.0, 10.0, 1
            elif i % 2:
                tipo, custo, parada, falhou = "Preventiva", 300.0, 0.0, 0
            else:
                tipo, custo, parada, falhou = "Inspeção de Rotina", 100.0, 0.0, 0
            linhas.append({"equipamento": tag, "data": d.strftime("%Y-%m-%d"), "tipo_manutencao": tipo,
                           "custo_manutencao": custo, "tempo_parada": parada, "falhou": falhou,
                           "componente": "Rolamento" if falhou else None})
    historico = pd.DataFrame(linhas)
    ind = []
    for tag, g in historico.groupby("equipamento"):
        ind.append({"equipamento": tag, "numero_falhas": int(g.falhou.sum()),
                    "downtime_total_horas": g.tempo_parada.sum(), "custo_total": g.custo_manutencao.sum(),
                    "custo_corretiva": g[g.tipo_manutencao == "Corretiva"].custo_manutencao.sum(),
                    "custo_preventiva": g[g.tipo_manutencao == "Preventiva"].custo_manutencao.sum(),
                    "n_corretivas": int((g.tipo_manutencao == "Corretiva").sum()),
                    "n_preventivas": int((g.tipo_manutencao == "Preventiva").sum()),
                    "periodo_monitorado_dias": 90, "mtbf_horas": 500.0, "mttr_horas": 10.0,
                    "disponibilidade_pct": 99.0})
    previsoes = pd.DataFrame([
        # A-1 tem MAIS risco, mas B-2 tem criticidade Alta: 70+30 = 100 > 80+15 = 95
        {"equipamento": "A-1", "risco_falha": 80.0, "classificacao_risco": "Crítico", "principais_fatores": "vibracao"},
        {"equipamento": "B-2", "risco_falha": 70.0, "classificacao_risco": "Alto risco", "principais_fatores": "temperatura"},
        {"equipamento": "C-3", "risco_falha": 20.0, "classificacao_risco": "Normal", "principais_fatores": "pressao"},
    ])
    return {"equipamentos": equipamentos, "historico": historico, "indicadores": pd.DataFrame(ind),
            "previsoes": previsoes, "alertas": pd.DataFrame()}


def test_prioridade_unica_combina_risco_e_criticidade(dados):
    b = BaseConhecimento(dados)
    assert b.priorizar()["equipamento"].tolist() == ["B-2", "A-1", "C-3"]


def test_mesma_ordem_em_todos_os_lugares(dados):
    b = BaseConhecimento(dados)
    ordem = b.priorizar()["equipamento"].tolist()
    assert b.criticos()["equipamento"].tolist() == ordem[:2]
    assert b.plano_agendamento()["equipamento"].tolist() == ordem
    texto = AssistenteLocal(dados).responder("Quais máquinas precisam de atenção?").texto
    assert texto.index("B-2") < texto.index("A-1")


def test_custos_incluem_todos_os_tipos_e_somam_100(dados):
    b = BaseConhecimento(dados)
    tipos = b.custos_por_tipo()
    assert set(tipos["tipo"]) == {"Preventiva", "Corretiva", "Inspeção de Rotina"}
    assert tipos["custo"].sum() == pytest.approx(b.resumo_kpis()["custo_total"])
    assert tipos["pct_custo"].sum() == pytest.approx(100)
    assert sum(int(p.rstrip("%")) for p in pct_100(tipos["pct_custo"])) == 100


def test_barras_por_equipamento_somam_o_total_da_ficha(dados):
    b = BaseConhecimento(dados)
    por_equip = b.custos_por_equipamento().set_index("equipamento")
    for tag in ["A-1", "B-2", "C-3"]:
        assert por_equip.loc[tag, "total"] == pytest.approx(b.linha(tag)["custo_total"])


def test_mtbf_e_mttr_da_planta_usam_totais(dados):
    r = BaseConhecimento(dados).resumo_kpis()
    falhas, parada, horas = 7, 70.0, 3 * 90 * 24
    assert r["mttr_planta"] == pytest.approx(parada / falhas)
    assert r["mtbf_planta"] == pytest.approx((horas - parada) / falhas)
    assert r["pct_corretiva_ordens"] == pytest.approx(7 / 30 * 100)


def test_percentuais_sempre_somam_100():
    for valores in ([52.39, 25.95, 21.66], [1, 1, 1], [33.3, 33.3, 33.4], [99.6, 0.4]):
        assert sum(int(p.rstrip("%")) for p in pct_100(valores)) == 100


def test_sugestoes_vem_dos_dados_filtrados(dados):
    from src.assistant.local import sugestoes_iniciais
    so_embalagem = {k: (v[v["equipamento"] == "C-3"] if len(v) else v) for k, v in dados.items()}
    texto = " ".join(sugestoes_iniciais(BaseConhecimento(so_embalagem)))
    assert "C-3" in texto and "A-1" not in texto and "B-2" not in texto


def test_modelo_em_uso_ignora_metadado_sem_pkl(tmp_path, monkeypatch):
    import src.prediction.predict_risk as pr
    meta = {"algoritmo": "Random Forest", "versao": "v{}", "metricas": {}}
    for v in (1, 2):
        (tmp_path / f"modelo_falha_v{v}_metadata.json").write_text(json.dumps({**meta, "versao": f"v{v}"}))
    (tmp_path / "modelo_falha_v1.pkl").write_bytes(b"x")  # só o v1 tem modelo nesta máquina
    monkeypatch.setattr(pr, "MODELS_DIR", tmp_path)
    assert pr.metadados_modelo_em_uso()["versao"] == "v1"
