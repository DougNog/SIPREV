"""
src/assistant/ia.py
======================
Modo IA (opcional) do assistente, usando a API do Claude (Anthropic).

Só é ativado quando existe uma chave de API configurada
(variável de ambiente ANTHROPIC_API_KEY ou .streamlit/secrets.toml).
Sem chave, o dashboard usa o modo local automaticamente.

Como funciona (tool use):
  - O modelo recebe a pergunta e uma lista de FERRAMENTAS que consultam
    a BaseConhecimento (as mesmas usadas pelo modo local).
  - Ele decide quais ferramentas chamar; o código executa a consulta
    nos dados locais e devolve o resultado.
  - Com os resultados, o modelo escreve a resposta.

Assim o modelo raciocina sobre a pergunta, mas os números continuam
vindo do pipeline. O que vai para a API são só os resultados das
consultas (tabelas pequenas), não o banco inteiro.
"""

from __future__ import annotations

import json
import os

import pandas as pd

from src.assistant.base import METRICAS, BaseConhecimento
from src.assistant.local import ICONES
from src.assistant.resposta import Grafico, Resposta

MODELO_PADRAO = "claude-sonnet-5"
MAX_RODADAS_FERRAMENTAS = 6

_METRICAS_ENUM = list(METRICAS.keys())
_FILTROS_SCHEMA = {
    "area": {"type": "array", "items": {"type": "string"}, "description": "Áreas da planta"},
    "tipo_equipamento": {"type": "array", "items": {"type": "string"}, "description": "Tipos de equipamento (Bomba, Motor...)"},
    "criticidade": {"type": "array", "items": {"type": "string", "enum": ["Baixa", "Média", "Alta"]}},
    "classificacao_risco": {"type": "array", "items": {"type": "string", "enum": ["Normal", "Atenção", "Alto risco", "Crítico"]}},
}
_PERIODO_SCHEMA = {
    "inicio": {"type": "string", "description": "Data inicial AAAA-MM-DD (opcional)"},
    "fim": {"type": "string", "description": "Data final AAAA-MM-DD (opcional)"},
}

FERRAMENTAS = [
    {
        "name": "listar_equipamentos",
        "description": "Lista equipamentos com risco, status, área, tipo e criticidade. Aceita filtros.",
        "input_schema": {"type": "object", "properties": dict(_FILTROS_SCHEMA)},
    },
    {
        "name": "status_equipamento",
        "description": "Detalhes completos de um equipamento: risco de falha, status, fatores do modelo, leituras de sensores, KPIs (MTBF, MTTR, disponibilidade, falhas, custos), alerta e posição no ranking.",
        "input_schema": {"type": "object", "properties": {"tag": {"type": "string"}}, "required": ["tag"]},
    },
    {
        "name": "ranking",
        "description": "Ranking de equipamentos por uma métrica. ordem: 'pior'/'melhor' (já considera se valor alto é ruim) ou 'maior'/'menor'. Com período, falhas/custo/downtime são recalculados do histórico.",
        "input_schema": {"type": "object", "properties": {
            "metrica": {"type": "string", "enum": _METRICAS_ENUM},
            "ordem": {"type": "string", "enum": ["pior", "melhor", "maior", "menor"]},
            "n": {"type": "integer", "minimum": 1, "maximum": 20},
            **_FILTROS_SCHEMA, **_PERIODO_SCHEMA,
        }, "required": ["metrica"]},
    },
    {
        "name": "comparar",
        "description": "Compara dois ou mais equipamentos lado a lado.",
        "input_schema": {"type": "object", "properties": {
            "tags": {"type": "array", "items": {"type": "string"}, "minItems": 2},
            "metricas": {"type": "array", "items": {"type": "string", "enum": _METRICAS_ENUM}},
        }, "required": ["tags"]},
    },
    {
        "name": "resumo_kpis",
        "description": "Resumo de KPIs (disponibilidade, MTBF, MTTR, falhas, custos, downtime, % corretiva, contagem por status) para toda a planta ou um filtro/período.",
        "input_schema": {"type": "object", "properties": {**_FILTROS_SCHEMA, **_PERIODO_SCHEMA}},
    },
    {
        "name": "agrupar",
        "description": "Agrega uma métrica por dimensão (area, tipo_equipamento, criticidade, classificacao_risco).",
        "input_schema": {"type": "object", "properties": {
            "dimensao": {"type": "string", "enum": ["area", "tipo_equipamento", "criticidade", "classificacao_risco"]},
            "metrica": {"type": "string", "enum": _METRICAS_ENUM},
            **_PERIODO_SCHEMA,
        }, "required": ["dimensao", "metrica"]},
    },
    {
        "name": "plano_manutencao",
        "description": "Plano de agendamento por faixa de risco (Crítico: imediato, Alto risco: 7 dias, Atenção: 21 dias, Normal: 60 dias).",
        "input_schema": {"type": "object", "properties": dict(_FILTROS_SCHEMA)},
    },
    {
        "name": "componentes_que_mais_falham",
        "description": "Falhas por componente (contagem e custo), para um equipamento, um filtro ou a planta toda.",
        "input_schema": {"type": "object", "properties": {"tag": {"type": "string"}, **_FILTROS_SCHEMA, **_PERIODO_SCHEMA}},
    },
    {
        "name": "tendencia",
        "description": "Série temporal de uma variável (sensores: média; numero_falhas/custo_total/downtime_total_horas: soma). frequencia: M (mensal), Q (trimestral), A (anual).",
        "input_schema": {"type": "object", "properties": {
            "tag": {"type": "string"},
            "variavel": {"type": "string", "enum": ["temperatura", "vibracao", "corrente", "pressao", "horas_operacao",
                                                     "numero_falhas", "custo_total", "downtime_total_horas"]},
            "frequencia": {"type": "string", "enum": ["M", "Q", "A"]},
            **_FILTROS_SCHEMA,
        }, "required": ["variavel"]},
    },
    {
        "name": "falhas_recentes",
        "description": "Últimas falhas registradas de um equipamento (data, componente, horas paradas, custo).",
        "input_schema": {"type": "object", "properties": {"tag": {"type": "string"}, "n": {"type": "integer"}},
                         "required": ["tag"]},
    },
    {
        "name": "recomendacoes",
        "description": "Ações recomendadas para um equipamento com base no risco, fatores e componentes que mais falham.",
        "input_schema": {"type": "object", "properties": {"tag": {"type": "string"}}, "required": ["tag"]},
    },
]


def chave_api_configurada(api_key: str | None = None) -> str | None:
    return api_key or os.environ.get("ANTHROPIC_API_KEY")


def _df_para_json(df: pd.DataFrame, limite: int = 60) -> list[dict]:
    if df is None or len(df) == 0:
        return []
    df = df.head(limite).copy()
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
        elif pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].round(2)
    return json.loads(df.to_json(orient="records", force_ascii=False))


def _limpar(valor):
    if isinstance(valor, float):
        return None if pd.isna(valor) else round(valor, 2)
    if isinstance(valor, (pd.Timestamp,)):
        return valor.strftime("%Y-%m-%d")
    if hasattr(valor, "item"):
        return valor.item()
    return valor


class AssistenteIA:
    fonte = "ia"

    def __init__(self, dados: dict, api_key: str | None = None, modelo: str | None = None, cliente=None):
        self.base = BaseConhecimento(dados)
        self.modelo = modelo or os.environ.get("MAINTENANCE_AI_MODELO", MODELO_PADRAO)
        if cliente is None:
            import anthropic  # import tardio: só é necessário no modo IA
            cliente = anthropic.Anthropic(api_key=chave_api_configurada(api_key))
        self.cliente = cliente

    # -----------------------------------------------------------------
    def _prompt_sistema(self) -> str:
        b = self.base
        data_ref = b.data_mais_recente()
        return (
            "Você é o assistente de manutenção industrial do Maintenance AI, usado por engenheiros e técnicos de "
            "manutenção de uma planta. Responda sempre em português do Brasil.\n\n"
            "Regras:\n"
            "1. Use as ferramentas para buscar QUALQUER número. Nunca invente valores, datas ou equipamentos.\n"
            "2. Se os dados não permitirem responder, diga isso claramente e sugira o que é possível perguntar.\n"
            "3. Seja direto: comece pela resposta, depois o porquê, depois a ação recomendada. Use markdown "
            "(negrito, listas curtas). Evite textos longos.\n"
            "4. Formate números no padrão brasileiro (1.234,56; R$ 1.234,56; 45%).\n"
            "5. O risco de falha vem de um modelo de ML; fatores indicam correlação, não causa confirmada. "
            "Recomendações são apoio à decisão; a decisão final é do engenheiro responsável.\n"
            "6. Em perguntas de acompanhamento ('e ele?', 'e a vibração?'), use o equipamento da conversa.\n\n"
            f"Contexto da planta: equipamentos {', '.join(b.tags)}; áreas {', '.join(b.valores_unicos('area'))}; "
            f"tipos {', '.join(b.valores_unicos('tipo_equipamento'))}. "
            "Faixas de risco: Normal 0–30%, Atenção 30–60%, Alto risco 60–80%, Crítico 80–100%. "
            + (f"O histórico vai até {data_ref.strftime('%d/%m/%Y')}. " if data_ref is not None and not pd.isna(data_ref) else "")
        )

    def _executar(self, nome: str, args: dict):
        b = self.base
        filtros = {k: args[k] for k in ("area", "tipo_equipamento", "criticidade", "classificacao_risco") if args.get(k)}
        periodo = {k: args[k] for k in ("inicio", "fim") if args.get(k)} or None
        if periodo:
            periodo["rotulo"] = f"{periodo.get('inicio', '...')} a {periodo.get('fim', '...')}"
        if nome == "listar_equipamentos":
            df = b.filtrar(filtros or None)
            cols = [c for c in ["equipamento", "area", "tipo_equipamento", "criticidade", "risco_falha",
                                "classificacao_risco", "principais_fatores"] if c in df.columns]
            return df[cols].sort_values("risco_falha", ascending=False), None
        if nome == "status_equipamento":
            info = b.status_equipamento(args["tag"])
            return ({k: _limpar(v) for k, v in info.items()} if info else {"erro": "equipamento não encontrado"}), None
        if nome == "ranking":
            df = b.ranking(args["metrica"], args.get("ordem", "pior"), args.get("n", 5), filtros or None, periodo)
            graf = Grafico("barra_h", df, "equipamento", args["metrica"], METRICAS[args["metrica"]].nome.capitalize(),
                           cor="classificacao_risco" if "classificacao_risco" in df.columns else None) if len(df) else None
            return df, graf
        if nome == "comparar":
            return b.comparar(args["tags"], args.get("metricas")), None
        if nome == "resumo_kpis":
            return {k: _limpar(v) if not isinstance(v, dict) else v for k, v in b.resumo_kpis(filtros or None, periodo).items()}, None
        if nome == "agrupar":
            df = b.agrupar(args["dimensao"], args["metrica"], periodo)
            graf = Grafico("barra", df, args["dimensao"], args["metrica"], METRICAS[args["metrica"]].nome.capitalize()) if len(df) else None
            return df, graf
        if nome == "plano_manutencao":
            return b.plano_agendamento(filtros or None), None
        if nome == "componentes_que_mais_falham":
            df = b.falhas_por_componente(args.get("tag"), filtros or None, periodo)
            graf = Grafico("barra", df.head(8), "componente", "falhas", "Falhas por componente") if len(df) else None
            return df, graf
        if nome == "tendencia":
            df = b.tendencia(args.get("tag"), args["variavel"], args.get("frequencia", "M"), filtros or None)
            graf = Grafico("linha", df, "periodo", args["variavel"], METRICAS[args["variavel"]].nome.capitalize()) if len(df) else None
            return df, graf
        if nome == "falhas_recentes":
            return b.falhas_recentes(args["tag"], args.get("n", 5)), None
        if nome == "recomendacoes":
            return {"equipamento": args["tag"], "acoes": b.recomendacoes(args["tag"])}, None
        return {"erro": f"ferramenta desconhecida: {nome}"}, None

    # -----------------------------------------------------------------
    def responder(self, pergunta: str, contexto: dict | None = None, historico: list[dict] | None = None) -> Resposta:
        mensagens = []
        for msg in (historico or [])[-8:]:
            if msg.get("role") in ("user", "assistant") and msg.get("content"):
                mensagens.append({"role": msg["role"], "content": str(msg["content"])[:4000]})
        while mensagens and mensagens[0]["role"] != "user":
            mensagens.pop(0)
        mensagens.append({"role": "user", "content": pergunta})

        tabela, grafico, tags_usadas = None, None, []
        for _ in range(MAX_RODADAS_FERRAMENTAS):
            resp = self.cliente.messages.create(
                model=self.modelo, max_tokens=1500, system=self._prompt_sistema(),
                tools=FERRAMENTAS, messages=mensagens,
            )
            if resp.stop_reason != "tool_use":
                texto = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
                return Resposta(texto or "Não consegui gerar uma resposta.", tabela=tabela, grafico=grafico,
                                intencao="ia", fonte="ia", contexto={"tags": tags_usadas})
            mensagens.append({"role": "assistant", "content": resp.content})
            resultados = []
            for bloco in resp.content:
                if getattr(bloco, "type", "") != "tool_use":
                    continue
                try:
                    resultado, graf = self._executar(bloco.name, dict(bloco.input or {}))
                    if bloco.input and bloco.input.get("tag"):
                        tags_usadas = [bloco.input["tag"]]
                    if isinstance(resultado, pd.DataFrame):
                        if len(resultado) and bloco.name not in ("listar_equipamentos",):
                            tabela = resultado
                        conteudo = json.dumps(_df_para_json(resultado), ensure_ascii=False, default=str)
                    else:
                        conteudo = json.dumps(resultado, ensure_ascii=False, default=str)
                    if graf is not None:
                        grafico = graf
                    resultados.append({"type": "tool_result", "tool_use_id": bloco.id, "content": conteudo})
                except Exception as exc:  # erro de consulta volta para o modelo, que pode tentar de novo
                    resultados.append({"type": "tool_result", "tool_use_id": bloco.id,
                                       "content": f"Erro ao consultar: {exc}", "is_error": True})
            mensagens.append({"role": "user", "content": resultados})
        return Resposta("A pergunta exigiu consultas demais. Tente ser mais específico.", fonte="ia", intencao="ia")


__all__ = ["AssistenteIA", "FERRAMENTAS", "chave_api_configurada", "ICONES"]
