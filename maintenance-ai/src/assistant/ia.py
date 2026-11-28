"""
src/assistant/ia.py
======================
Modo IA (opcional) do assistente, usando a API da Groq.

Só é ativado quando existe uma chave de API configurada
(variável de ambiente GROQ_API_KEY ou .streamlit/secrets.toml).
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

# Usa os certificados do Windows/macOS em vez da lista própria do Python.
# Sem isso, antivírus que inspecionam HTTPS (Avast, Kaspersky...) ou proxies
# de empresa/faculdade fazem a chamada à Groq falhar com
# "CERTIFICATE_VERIFY_FAILED" / "Connection error", mesmo com a chave certa.
try:
    import truststore

    truststore.inject_into_ssl()
except ImportError:  # sem o pacote, segue com os certificados padrão do Python
    pass

from src.assistant.base import METRICAS, BaseConhecimento
from src.assistant.resposta import Grafico, Resposta
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Modelos da Groq que suportam chamada de ferramentas (tool use).
# O rótulo é o que aparece no seletor do dashboard.
# Modelos de produção da Groq (out/2026). Os Llama 3.3 70B e 3.1 8B foram
# desligados pela Groq em 16/08/2026: https://console.groq.com/docs/deprecations
MODELOS = {
    "openai/gpt-oss-120b": "GPT-OSS 120B — respostas mais elaboradas",
    "openai/gpt-oss-20b": "GPT-OSS 20B — mais rápido, para perguntas simples",
}
MODELO_PADRAO = "openai/gpt-oss-120b"


def _modelo_indisponivel(exc: Exception) -> bool:
    """Erro da Groq dizendo que o modelo não existe mais (ou nunca existiu)."""
    texto = str(exc).lower()
    return any(t in texto for t in ("model_not_found", "model_decommissioned", "does not exist", "decommissioned"))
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
    return api_key or os.environ.get("GROQ_API_KEY")


def _ferramentas_openai() -> list[dict]:
    """Converte FERRAMENTAS para o formato de function calling da Groq."""
    return [
        {"type": "function",
         "function": {"name": f["name"], "description": f["description"], "parameters": f["input_schema"]}}
        for f in FERRAMENTAS
    ]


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
            import groq  # import tardio: só é necessário no modo IA

            chave = chave_api_configurada(api_key)
            if not chave:
                raise RuntimeError("GROQ_API_KEY não configurada.")
            cliente = groq.Groq(api_key=chave)
        self.cliente = cliente

    # -----------------------------------------------------------------
    def _prompt_sistema(self) -> str:
        b = self.base
        data_ref = b.data_mais_recente()
        return (
            "Você é o assistente de manutenção industrial do SIPREV (Sistema Inteligente de Previsão de Falhas), usado por engenheiros e técnicos de "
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
            "Faixas de risco: Normal 0–30, Atenção 30–60, Alto risco 60–80, Crítico 80–100. "
            "O risco é um ÍNDICE do modelo (0–100), não a probabilidade real de falha: não diga 'X% de chance'. "
            "Para dizer o que atender primeiro, use a ordem de prioridade (risco + peso da criticidade: "
            "Alta +30, Média +15, Baixa +5), não só o risco. "
            + (f"Ordem de prioridade atual: {', '.join(b.priorizar()['equipamento'].head(8))}. " if len(b.visao) else "")
            + "Custos incluem todos os tipos de manutenção (preventiva, corretiva e inspeção). "
            + (f"O histórico vai até {data_ref.strftime('%d/%m/%Y')}. " if data_ref is not None and not pd.isna(data_ref) else "")
        )

    def _executar(self, nome: str, args: dict):
        b = self.base
        filtros = {k: args[k] for k in ("area", "tipo_equipamento", "criticidade", "classificacao_risco") if args.get(k)}
        periodo = {k: args[k] for k in ("inicio", "fim") if args.get(k)} or None
        if periodo:
            periodo["rotulo"] = f"{periodo.get('inicio', '...')} a {periodo.get('fim', '...')}"
        if nome == "listar_equipamentos":
            df = b.priorizar(filtros or None)
            cols = [c for c in ["equipamento", "area", "tipo_equipamento", "criticidade", "risco_falha",
                                "classificacao_risco", "prioridade", "prazo", "principais_fatores"] if c in df.columns]
            return df[cols], None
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
    def _criar_resposta(self, mensagens: list[dict]):
        """Chama a Groq. Se o modelo escolhido foi desligado, tenta os outros
        modelos da lista antes de desistir (aí o painel cai para o modo local)."""
        candidatos = [self.modelo] + [m for m in MODELOS if m != self.modelo]
        erro = None
        for modelo in candidatos:
            parametros = dict(model=modelo, max_tokens=4000, temperature=0.2,
                              tools=_ferramentas_openai(), messages=mensagens)
            if modelo.startswith("openai/gpt-oss"):
                # os GPT-OSS "pensam" antes de responder e esse raciocínio gasta tokens;
                # esforço baixo deixa a resposta mais rápida e sobra espaço para o texto
                parametros["reasoning_effort"] = "low"
            try:
                try:
                    resp = self.cliente.chat.completions.create(**parametros)
                except TypeError:  # biblioteca groq antiga, sem reasoning_effort
                    parametros.pop("reasoning_effort", None)
                    resp = self.cliente.chat.completions.create(**parametros)
            except Exception as exc:
                if not _modelo_indisponivel(exc):
                    raise
                logger.warning(f"Modelo {modelo} indisponível na Groq; tentando o próximo da lista.")
                erro = exc
                continue
            self.modelo = modelo
            return resp
        raise erro

    def responder(self, pergunta: str, contexto: dict | None = None, historico: list[dict] | None = None) -> Resposta:
        mensagens = []
        for msg in (historico or [])[-8:]:
            if msg.get("role") in ("user", "assistant") and msg.get("content"):
                mensagens.append({"role": msg["role"], "content": str(msg["content"])[:4000]})
        while mensagens and mensagens[0]["role"] != "user":
            mensagens.pop(0)
        mensagens.append({"role": "user", "content": pergunta})

        mensagens.insert(0, {"role": "system", "content": self._prompt_sistema()})

        tabela, grafico, tags_usadas = None, None, []
        for _ in range(MAX_RODADAS_FERRAMENTAS):
            resp = self._criar_resposta(mensagens)
            msg = resp.choices[0].message
            chamadas = msg.tool_calls or []
            if not chamadas:
                texto = (msg.content or "").strip()
                return Resposta(texto or "Não consegui gerar uma resposta.", tabela=tabela, grafico=grafico,
                                intencao="ia", fonte="ia", contexto={"tags": tags_usadas})

            mensagens.append({
                "role": "assistant", "content": msg.content or "",
                "tool_calls": [{"id": c.id, "type": "function",
                                "function": {"name": c.function.name, "arguments": c.function.arguments}}
                               for c in chamadas],
            })
            for chamada in chamadas:
                nome = chamada.function.name
                try:
                    args = json.loads(chamada.function.arguments or "{}")
                    resultado, graf = self._executar(nome, args)
                    if args.get("tag"):
                        tags_usadas = [args["tag"]]
                    if isinstance(resultado, pd.DataFrame):
                        if len(resultado) and nome != "listar_equipamentos":
                            tabela = resultado
                        conteudo = json.dumps(_df_para_json(resultado), ensure_ascii=False, default=str)
                    else:
                        conteudo = json.dumps(resultado, ensure_ascii=False, default=str)
                    if graf is not None:
                        grafico = graf
                except Exception as exc:  # erro de consulta volta para o modelo, que pode tentar de novo
                    conteudo = f"Erro ao consultar: {exc}"
                mensagens.append({"role": "tool", "tool_call_id": chamada.id, "name": nome, "content": conteudo})
        return Resposta("A pergunta exigiu consultas demais. Tente ser mais específico.", fonte="ia", intencao="ia")


__all__ = ["AssistenteIA", "FERRAMENTAS", "MODELOS", "MODELO_PADRAO", "chave_api_configurada"]
