import pandas as pd
import pytest

from src.dashboard.chatbot import (
    _extrair_equipamento,
    _normalizar,
    gerar_relatorio_executivo,
    responder_pergunta,
)


@pytest.fixture
def dados_fake():
    equipamentos = pd.DataFrame([
        {"equipamento": "P-101", "tipo_equipamento": "Bomba", "area": "Utilidades", "criticidade": "Alta"},
        {"equipamento": "M-201", "tipo_equipamento": "Motor", "area": "Fermentação", "criticidade": "Média"},
    ])
    indicadores = pd.DataFrame([
        {
            "equipamento": "P-101", "mtbf_horas": 500.0, "mttr_horas": 4.0,
            "disponibilidade_pct": 98.5, "downtime_total_horas": 12.0,
            "n_corretivas": 3, "n_preventivas": 10, "custo_total": 5000.0,
            "custo_corretiva": 3000.0, "custo_preventiva": 2000.0, "numero_falhas": 3,
        },
        {
            "equipamento": "M-201", "mtbf_horas": None, "mttr_horas": None,
            "disponibilidade_pct": 100.0, "downtime_total_horas": 0.0,
            "n_corretivas": 0, "n_preventivas": 5, "custo_total": 1000.0,
            "custo_corretiva": 0.0, "custo_preventiva": 1000.0, "numero_falhas": 0,
        },
    ])
    previsoes = pd.DataFrame([
        {
            "equipamento": "P-101", "area": "Utilidades", "risco_falha": 85.0,
            "classificacao_risco": "Crítico", "principais_fatores": "vibracao; temperatura",
            "temperatura": 70.0, "vibracao": 5.0, "horas_operacao": 3000.0,
            "dias_desde_ultima_manutencao": 90,
        },
        {
            "equipamento": "M-201", "area": "Fermentação", "risco_falha": 15.0,
            "classificacao_risco": "Normal", "principais_fatores": "horas_operacao",
            "temperatura": 60.0, "vibracao": 2.0, "horas_operacao": 500.0,
            "dias_desde_ultima_manutencao": 10,
        },
    ])
    alertas = pd.DataFrame([
        {"equipamento": "P-101", "nivel": "CRÍTICO", "prioridade": 115.0, "risco_falha": 85.0, "criticidade": "Alta"},
    ])
    historico = pd.DataFrame([
        {"equipamento": "P-101", "falhou": 1, "custo_manutencao": 1000.0},
    ])
    return {
        "equipamentos": equipamentos,
        "indicadores": indicadores,
        "previsoes": previsoes,
        "alertas": alertas,
        "historico": historico,
    }


def test_normalizar_remove_acentos_e_minusculas():
    assert _normalizar("Qual o RISCO do M-201?") == "qual o risco do m-201?"


def test_extrair_equipamento_encontra_tag_com_variacoes():
    tags = ["P-101", "M-201"]
    assert _extrair_equipamento(_normalizar("qual o risco do p101"), tags) == "P-101"
    assert _extrair_equipamento(_normalizar("status do M-201"), tags) == "M-201"
    assert _extrair_equipamento(_normalizar("nenhuma tag aqui"), tags) is None


def test_pergunta_quais_maquinas_precisam_atencao(dados_fake):
    resposta = responder_pergunta("Quais máquinas precisam de atenção?", dados_fake)
    assert "P-101" in resposta
    assert "M-201" not in resposta  # M-201 está Normal, não deve aparecer


def test_pergunta_status_equipamento(dados_fake):
    resposta = responder_pergunta("Qual o risco do P-101?", dados_fake)
    assert "85" in resposta
    assert "Crítico" in resposta


def test_pergunta_quando_agendar_manutencao_critico(dados_fake):
    resposta = responder_pergunta("Quando devo agendar a manutenção do P-101?", dados_fake)
    assert "IMEDIATAMENTE" in resposta


def test_pergunta_quando_agendar_manutencao_normal(dados_fake):
    resposta = responder_pergunta("Quando marcar a manutenção do M-201?", dados_fake)
    assert "60 dias" in resposta


def test_pergunta_kpi_equipamento(dados_fake):
    resposta = responder_pergunta("Qual o MTBF do P-101?", dados_fake)
    assert "500" in resposta


def test_pergunta_kpi_geral_custo(dados_fake):
    resposta = responder_pergunta("Quanto custou a manutenção no total?", dados_fake)
    assert "6.000,00" in resposta  # 5000 + 1000, formato brasileiro


def test_pergunta_relatorio_geral(dados_fake):
    resposta = responder_pergunta("Me dê um relatório geral", dados_fake)
    assert "RELATÓRIO EXECUTIVO" in resposta
    assert "P-101" in resposta


def test_pergunta_nao_reconhecida_retorna_ajuda(dados_fake):
    resposta = responder_pergunta("qual a previsão do tempo hoje", dados_fake)
    assert "Não entendi" in resposta


def test_gerar_relatorio_executivo_contem_secoes_esperadas(dados_fake):
    relatorio = gerar_relatorio_executivo(dados_fake)
    assert "RELATÓRIO EXECUTIVO" in relatorio
    assert "EQUIPAMENTOS EM RISCO" in relatorio
    assert "ALERTAS ATIVOS" in relatorio
