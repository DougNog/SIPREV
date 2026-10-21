from types import SimpleNamespace

import pandas as pd
import pytest

from src.assistant import MODELO_PADRAO, MODELOS, Assistente, AssistenteLocal
from src.assistant.formatacao import brl, num
from src.assistant.nlu import corrigir_digitacao, entender, normalizar


@pytest.fixture
def dados():
    equipamentos = pd.DataFrame([
        {"equipamento": "P-101", "tipo_equipamento": "Bomba", "area": "Utilidades", "criticidade": "Alta"},
        {"equipamento": "P-102", "tipo_equipamento": "Bomba", "area": "Embalagem", "criticidade": "Média"},
        {"equipamento": "M-201", "tipo_equipamento": "Motor", "area": "Fermentação", "criticidade": "Alta"},
    ])
    indicadores = pd.DataFrame([
        {"equipamento": "P-101", "mtbf_horas": 500.0, "mttr_horas": 4.0, "disponibilidade_pct": 98.5,
         "downtime_total_horas": 12.0, "n_corretivas": 3, "n_preventivas": 10, "custo_total": 5000.0,
         "custo_corretiva": 3000.0, "custo_preventiva": 2000.0, "numero_falhas": 3},
        {"equipamento": "P-102", "mtbf_horas": 300.0, "mttr_horas": 6.0, "disponibilidade_pct": 96.0,
         "downtime_total_horas": 40.0, "n_corretivas": 6, "n_preventivas": 8, "custo_total": 9000.0,
         "custo_corretiva": 7000.0, "custo_preventiva": 2000.0, "numero_falhas": 6},
        {"equipamento": "M-201", "mtbf_horas": None, "mttr_horas": None, "disponibilidade_pct": 100.0,
         "downtime_total_horas": 0.0, "n_corretivas": 0, "n_preventivas": 5, "custo_total": 1000.0,
         "custo_corretiva": 0.0, "custo_preventiva": 1000.0, "numero_falhas": 0},
    ])
    previsoes = pd.DataFrame([
        {"equipamento": "P-101", "risco_falha": 85.0, "classificacao_risco": "Crítico",
         "principais_fatores": "vibracao; temperatura"},
        {"equipamento": "P-102", "risco_falha": 65.0, "classificacao_risco": "Alto risco",
         "principais_fatores": "temperatura; corrente"},
        {"equipamento": "M-201", "risco_falha": 15.0, "classificacao_risco": "Normal",
         "principais_fatores": "horas_operacao"},
    ])
    alertas = pd.DataFrame([
        {"equipamento": "P-101", "nivel": "CRÍTICO", "prioridade": 115.0, "risco_falha": 85.0, "criticidade": "Alta"},
        {"equipamento": "P-102", "nivel": "ALTO", "prioridade": 80.0, "risco_falha": 65.0, "criticidade": "Média"},
    ])
    linhas = []
    for i, data in enumerate(pd.date_range("2024-01-01", periods=24, freq="MS")):
        for tag, vib in [("P-101", 3 + i * 0.2), ("P-102", 4.0), ("M-201", 2.0)]:
            falhou = int(tag == "P-101" and i % 4 == 0) or int(tag == "P-102" and i % 6 == 0)
            linhas.append({
                "equipamento": tag, "data": data.strftime("%Y-%m-%d"), "temperatura": 60.0 + (tag == "P-102") * 10,
                "vibracao": vib, "corrente": 12.0, "pressao": 4.0, "horas_operacao": 1000.0 + i * 100,
                "dias_desde_ultima_manutencao": 10, "numero_falhas_anteriores": 1,
                "tipo_manutencao": "Corretiva" if falhou else "Preventiva",
                "componente": ("Rolamento" if tag == "P-101" else "Selo Mecânico") if falhou else None,
                "tempo_parada": 5.0 if falhou else 0.0, "custo_manutencao": 1000.0 if falhou else 200.0,
                "falhou": falhou,
            })
    historico = pd.DataFrame(linhas)
    return {"equipamentos": equipamentos, "indicadores": indicadores, "previsoes": previsoes,
            "alertas": alertas, "historico": historico}


@pytest.fixture
def assistente(dados):
    return AssistenteLocal(dados)


# --- formatação ---------------------------------------------------------

def test_formatacao_brasileira():
    assert num(1234567.891, 2) == "1.234.567,89"
    assert brl(6000) == "R$ 6.000,00"
    assert num(None) == "N/D"


# --- interpretação (NLU) -------------------------------------------------

def test_normalizar_e_corrigir_digitacao():
    assert normalizar("Qual a VIBRAÇÃO?") == "qual a vibracao"
    assert "vibracao" in corrigir_digitacao("qual a vibrassao")
    assert "temperatura" in corrigir_digitacao("temperatra do motor")


def test_entender_extrai_varias_tags_filtros_e_periodo():
    e = entender("compare p101 e P 102 em 2024", ["P-101", "P-102", "M-201"], ["Utilidades"], ["Bomba"])
    assert e.tags == ["P-101", "P-102"]
    assert e.periodo["inicio"] == "2024-01-01"
    e = entender("quais bombas da utilidades estão em alto risco", ["P-101"], ["Utilidades"], ["Bomba"])
    assert e.tipos == ["Bomba"] and e.areas == ["Utilidades"] and e.status == ["Alto risco"]


def test_entender_ranking_top_n():
    e = entender("top 3 equipamentos com mais falhas", ["P-101"], [], [])
    assert e.n == 3 and e.ordem == "maior" and e.metricas == ["numero_falhas"]


# --- respostas locais -----------------------------------------------------

def test_lista_atencao_ordenada(assistente):
    r = assistente.responder("Quais máquinas precisam de atenção?")
    assert r.texto.index("P-101") < r.texto.index("P-102")
    assert "M-201" not in r.texto
    assert r.grafico is not None


def test_status_com_posicao_no_ranking(assistente):
    r = assistente.responder("Qual o risco do P-101?")
    # o risco é um índice (0–100), não uma porcentagem
    assert "índice de risco **85**" in r.texto and "85%" not in r.texto
    assert "Crítico" in r.texto and "1º maior risco" in r.texto


def test_explicar_risco_mostra_fatores(assistente):
    r = assistente.responder("Por que o P-102 está com risco alto?")
    assert r.intencao == "explicar"
    assert "Temperatura" in r.texto


def test_recomendacoes_incluem_componente_que_mais_falha(assistente):
    r = assistente.responder("O que devo fazer com o P-101?")
    assert r.intencao == "recomendacao"
    assert "IMEDIATA" in r.texto
    assert "Rolamento" in r.texto


def test_comparar_dois_equipamentos(assistente):
    r = assistente.responder("Compare P-101 e P-102")
    assert r.intencao == "comparar"
    assert r.tabela is not None and len(r.tabela) == 2


def test_ranking_pior_mtbf(assistente):
    r = assistente.responder("Qual equipamento tem o pior MTBF?")
    assert r.intencao == "ranking"
    primeiro = r.texto.split("1.")[1]
    assert "P-102" in primeiro.split("\n")[0]


def test_ranking_com_periodo_usa_historico(assistente):
    r = assistente.responder("top 2 equipamentos com mais falhas em 2025")
    assert r.intencao == "ranking"
    assert "2025" in r.texto


def test_agrupar_por_area(assistente):
    r = assistente.responder("Qual o custo total por área?")
    assert r.intencao == "agrupamento"
    assert "Embalagem" in r.texto


def test_contagem_por_status(assistente):
    r = assistente.responder("Quantos equipamentos estão críticos?")
    assert "**1**" in r.texto and "P-101" in r.texto


def test_filtro_por_tipo_e_status(assistente):
    r = assistente.responder("Quais bombas estão em alto risco?")
    assert "P-102" in r.texto and "P-101" not in r.texto


def test_tendencia_vibracao_em_alta(assistente):
    r = assistente.responder("Como evoluiu a vibração do P-101?")
    assert r.intencao == "tendencia" and "em alta" in r.texto
    assert r.grafico is not None and r.grafico.tipo == "linha"


def test_componentes_que_mais_falham(assistente):
    r = assistente.responder("Quais componentes mais falham?")
    assert r.intencao == "componentes" and "Rolamento" in r.texto


def test_plano_de_manutencao(assistente):
    r = assistente.responder("Monte o plano de manutenção")
    assert r.intencao == "plano" and "Imediato" in r.texto


def test_custo_corretiva_no_periodo(assistente):
    r = assistente.responder("Quanto gastamos com corretiva em 2024?")
    assert "corretiva" in r.texto and "R$" in r.texto


def test_contexto_da_conversa(assistente):
    r1 = assistente.responder("Qual o risco do P-102?")
    r2 = assistente.responder("e a temperatura dele?", r1.contexto)
    assert "P-102" in r2.texto and "Temperatura" in r2.texto


def test_saudacao_e_agradecimento(assistente):
    assert assistente.responder("oi").intencao == "saudacao"
    assert assistente.responder("obrigado!").intencao == "agradecimento"


def test_pergunta_fora_do_escopo(assistente):
    assert "Não entendi" in assistente.responder("qual a previsão do tempo hoje").texto


def test_sem_dados_nao_quebra():
    vazio = {k: pd.DataFrame() for k in ["equipamentos", "indicadores", "previsoes", "alertas", "historico"]}
    assert "pipeline" in AssistenteLocal(vazio).responder("qual o risco?").texto


# --- modo híbrido / IA -----------------------------------------------------

class ClienteFalso:
    """Simula a API da Groq: primeiro pede a ferramenta status_equipamento,
    depois responde em texto."""

    def __init__(self):
        self.chamadas = 0
        self.chat = SimpleNamespace(completions=self)
        self.modelos_usados = []

    @staticmethod
    def _resposta(msg):
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    def create(self, **kwargs):
        self.chamadas += 1
        self.modelos_usados.append(kwargs["model"])
        assert kwargs["messages"][0]["role"] == "system"
        assert kwargs["tools"][0]["type"] == "function"
        assert "parameters" in kwargs["tools"][0]["function"]
        if self.chamadas == 1:
            chamada = SimpleNamespace(
                id="t1", type="function",
                function=SimpleNamespace(name="status_equipamento", arguments='{"tag": "P-101"}'))
            return self._resposta(SimpleNamespace(content=None, tool_calls=[chamada]))
        ultima = kwargs["messages"][-1]
        assert ultima["role"] == "tool" and ultima["tool_call_id"] == "t1"
        assert "85" in ultima["content"]  # o resultado da ferramenta veio dos dados locais
        return self._resposta(SimpleNamespace(content="O P-101 está com 85% de risco.", tool_calls=[]))


class ClienteArgumentoInvalido(ClienteFalso):
    """Na Groq os argumentos chegam como texto JSON. Se vierem quebrados, o
    erro volta para o modelo em vez de derrubar a resposta."""

    def create(self, **kwargs):
        self.chamadas += 1
        if self.chamadas == 1:
            chamada = SimpleNamespace(
                id="t1", type="function",
                function=SimpleNamespace(name="status_equipamento", arguments="{tag: P-101"))
            return self._resposta(SimpleNamespace(content=None, tool_calls=[chamada]))
        assert "Erro ao consultar" in kwargs["messages"][-1]["content"]
        return self._resposta(SimpleNamespace(content="Não consegui consultar esse equipamento.", tool_calls=[]))


class ClienteQuebrado:
    def __init__(self):
        self.chat = SimpleNamespace(completions=self)

    def create(self, **kwargs):
        raise RuntimeError("sem conexão")


def test_modo_ia_usa_ferramentas(dados):
    cliente = ClienteFalso()
    a = Assistente(dados, cliente_ia=cliente)
    assert a.modo == "ia"
    r = a.responder("Como está o P-101?")
    assert r.fonte == "ia" and "85%" in r.texto
    assert cliente.modelos_usados[0] == MODELO_PADRAO


def test_modo_ia_aceita_modelo_escolhido(dados):
    cliente = ClienteFalso()
    modelo = [m for m in MODELOS if m != MODELO_PADRAO][0]
    Assistente(dados, cliente_ia=cliente, modelo=modelo).responder("Como está o P-101?")
    assert cliente.modelos_usados[0] == modelo


def test_modo_ia_trata_argumentos_invalidos(dados):
    r = Assistente(dados, cliente_ia=ClienteArgumentoInvalido()).responder("Como está o P-101?")
    assert r.fonte == "ia"


def test_modo_ia_cai_para_local_se_falhar(dados):
    a = Assistente(dados, cliente_ia=ClienteQuebrado())
    r = a.responder("Qual o risco do P-101?")
    assert r.fonte == "local" and "**85**" in r.texto and "modo local" in r.texto


class ClienteModeloDesligado(ClienteFalso):
    """Simula a Groq quando o modelo escolhido foi desligado (erro 404)."""

    def create(self, **kwargs):
        if kwargs["model"] == "modelo-desligado":
            raise RuntimeError("Error code: 404 - {'error': {'message': 'The model `modelo-desligado` does not "
                               "exist or you do not have access to it.', 'code': 'model_not_found'}}")
        return super().create(**kwargs)


def test_modo_ia_troca_de_modelo_se_o_escolhido_foi_desligado(dados):
    cliente = ClienteModeloDesligado()
    a = Assistente(dados, cliente_ia=cliente, modelo="modelo-desligado")
    r = a.responder("Como está o P-101?")
    assert r.fonte == "ia"
    assert cliente.modelos_usados[0] == MODELO_PADRAO and a.ia.modelo == MODELO_PADRAO


def test_sem_chave_usa_modo_local(dados, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert Assistente(dados).modo == "local"


def test_textos_do_assistente_sem_emoji(assistente):
    """Status aparece escrito, nunca como emoji."""
    import re
    emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\uFE0F]")
    for pergunta in ["oi", "Quais máquinas precisam de atenção?", "Qual o risco do P-101?", "Monte o plano de manutenção",
                     "O que devo fazer com o P-101?", "Quantos equipamentos temos?", "Como evoluiu a vibração do P-101?"]:
        assert not emoji.search(assistente.responder(pergunta).texto), pergunta
