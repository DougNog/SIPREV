"""
src/assistant/nlu.py
=======================
Interpretação de linguagem natural do modo local (sem IA externa).

Transforma a pergunta em um `Entendimento`: quais equipamentos foram
citados, filtros (área, tipo, criticidade, status), métricas, ordem
(pior/melhor/maior/menor), quantidade (top N), período e quais
intenções aparecem no texto.

Tolera variações comuns de escrita: acentos, maiúsculas, tags escritas
como "p101", "P 101" ou "P-101", plural ("bombas") e pequenos erros de
digitação ("vibrassao", "temperatra"), corrigidos por similaridade.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import get_close_matches

import pandas as pd

# ---------------------------------------------------------------------
# Vocabulário
# ---------------------------------------------------------------------

# (expressão normalizada, métrica). Expressões mais longas primeiro.
EXPRESSOES_METRICAS: list[tuple[str, str]] = [
    ("risco de falha", "risco_falha"),
    ("riscos de falha", "risco_falha"),
    ("chance de quebra", "risco_falha"),
    ("tempo medio entre falhas", "mtbf_horas"),
    ("tempo medio de reparo", "mttr_horas"),
    ("tempo de reparo", "mttr_horas"),
    ("custo de corretiva", "custo_corretiva"),
    ("custo corretiv", "custo_corretiva"),
    ("gasto com corretiv", "custo_corretiva"),
    ("custo de preventiva", "custo_preventiva"),
    ("custo preventiv", "custo_preventiva"),
    ("gasto com preventiv", "custo_preventiva"),
    ("tempo parado", "downtime_total_horas"),
    ("tempo de parada", "downtime_total_horas"),
    ("horas paradas", "downtime_total_horas"),
    ("horas de parada", "downtime_total_horas"),
    ("horas de operacao", "horas_operacao"),
    ("horas de uso", "horas_operacao"),
    ("ultima manutencao", "dias_desde_ultima_manutencao"),
    ("sem manutencao", "dias_desde_ultima_manutencao"),
    ("chance de falha", "risco_falha"),
    ("probabilidade de falha", "risco_falha"),
    ("risco", "risco_falha"),
    ("probabilidade", "risco_falha"),
    ("perigos", "risco_falha"),
    ("prioridade", "prioridade"),
    ("mtbf", "mtbf_horas"),
    ("mttr", "mttr_horas"),
    ("disponibilidade", "disponibilidade_pct"),
    ("disponivel", "disponibilidade_pct"),
    ("downtime", "downtime_total_horas"),
    ("parada", "downtime_total_horas"),
    ("falha", "numero_falhas"),
    ("quebra", "numero_falhas"),
    ("quebrou", "numero_falhas"),
    ("custo", "custo_total"),
    ("custou", "custo_total"),
    ("gasto", "custo_total"),
    ("gastou", "custo_total"),
    ("gastamos", "custo_total"),
    ("despesa", "custo_total"),
    ("caro", "custo_total"),
    ("cara", "custo_total"),
    ("dinheiro", "custo_total"),
    ("temperatura", "temperatura"),
    ("aquecendo", "temperatura"),
    ("quente", "temperatura"),
    ("vibracao", "vibracao"),
    ("vibrando", "vibracao"),
    ("corrente", "corrente"),
    ("amperagem", "corrente"),
    ("pressao", "pressao"),
    ("horimetro", "horas_operacao"),
]

INTENCOES: dict[str, list[str]] = {
    "saudacao": ["oi", "ola", "bom dia", "boa tarde", "boa noite", "e ai", "hello", "hey"],
    "agradecimento": ["obrigad", "valeu", "agradec", "muito bom", "perfeito"],
    "ajuda": ["ajuda", "o que voce pode", "o que voce faz", "o que voce sabe", "help", "comandos",
              "como funciona", "como usar", "o que posso perguntar"],
    "relatorio": ["relatorio", "resumo geral", "visao geral", "panorama", "resumo executivo", "overview",
                  "situacao geral", "como esta a planta", "como estamos", "resumo da planta", "status geral"],
    "agendamento": ["quando", "agendar", "agenda", "marcar", "programar", "cronograma", "plano de manutencao",
                    "prazo", "proxima manutencao", "programacao"],
    "comparar": ["compar", "versus", " vs ", "diferenca entre", " x "],
    "recomendacao": ["o que fazer", "o que devo fazer", "o que eu faco", "o que faco", "recomend", "sugest",
                     "acao", "acoes", "como resolver", "como reduzir", "como melhorar", "como diminuir",
                     "devo fazer", "plano de acao", "inspecionar", "providencia", "como evitar"],
    "explicar": ["por que", "porque", "motivo", "causa", "explica", "explique", "fatores", "o que esta causando",
                 "influencia", "justifica", "razao"],
    "tendencia": ["tendencia", "evolucao", "ao longo", "mes a mes", "por mes", "mensal", "subindo", "aumentando",
                  "caindo", "diminuindo", "variacao", "comportamento", "linha do tempo", "grafico de", "evoluiu",
                  "historico de vibracao", "historico de temperatura", "trimestral", "anual", "por ano"],
    "componentes": ["componente", "peca", "rolamento", "selo", "correia", "valvula", "eixo", "impelidor",
                    "acoplamento", "o que mais quebra", "o que mais falha", "modo de falha"],
    "historico_falhas": ["ultimas falhas", "falhas recentes", "quando falhou", "ultima falha", "historico de falhas",
                         "ultimas quebras"],
    "lista_atencao": ["atencao", "precisam", "preocup", "em risco", "alerta", "urgente", "priorizar", "perigo",
                      "problema", "situacao critica", "estao mal"],
    "contagem": ["quantos", "quantas", "numero de equipamentos", "quantidade de equipamentos"],
    "agrupamento": ["por area", "por tipo", "por criticidade", "cada area", "cada tipo", "por setor",
                    "entre as areas", "entre os tipos", "por status"],
    "lista": ["liste", "listar", "lista", "mostre", "mostrar", "quais sao", "todos os", "todas as"],
}

PALAVRAS_ORDEM = [
    ("piores", "pior"), ("pior", "pior"), ("melhores", "melhor"), ("melhor", "melhor"),
    ("mais critico", "pior"), ("mais em risco", "pior"), ("mais perigos", "pior"), ("mais preocupante", "pior"),
    ("mais caro", "maior"), ("mais cara", "maior"),
    ("maiores", "maior"), ("maior", "maior"), ("mais alto", "maior"), ("mais alta", "maior"), ("top", "maior"),
    ("menores", "menor"), ("menor", "menor"), ("mais baixo", "menor"), ("mais baixa", "menor"),
    ("menos", "menor"), ("mais", "maior"),
]

NUMEROS_EXTENSO = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
                   "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10}

PRONOMES_CONTEXTO = ["dele", "dela", "deles", "delas", "desse", "dessa", "deste", "desta", "esse equipamento",
                     "essa maquina", "ele", "ela", "nele", "nela", "o mesmo", "a mesma", "eles", "esses", "estes"]

# palavras comuns que nunca devem ser "corrigidas" para um termo técnico
NAO_CORRIGIR = {"previsao", "previsoes", "precisa", "precisam", "pressa", "quais", "quando", "quanto", "quantos",
                "quantas", "estao", "estado", "tempo", "sobre", "entre", "maquina", "maquinas", "equipamento",
                "equipamentos", "planta", "fabrica", "devemos", "preciso", "proximo", "proxima", "agora",
                "semana", "mostra", "mostre", "quero", "saber", "situacao", "geral", "todos", "todas",
                "correto", "correta", "parado", "carro", "claro", "cadas", "falar", "qualquer", "melhorar",
                "manutencao", "manutencoes", "grafico", "cuidar", "devido", "pecas", "aqueles", "porque"}


def normalizar(texto: str) -> str:
    texto = (texto or "").lower().strip()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[?!.,;:()\"'“”]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def _vocabulario() -> set[str]:
    vocab = set()
    for expr, _ in EXPRESSOES_METRICAS:
        vocab.update(expr.split())
    for lista in INTENCOES.values():
        for expr in lista:
            vocab.update(w for w in expr.split() if len(w) >= 4)
    vocab.update(["critico", "criticos", "criticidade", "normal", "normais", "bombas", "motores", "compressores",
                  "agitadores", "ventiladores", "fermentacao", "purificacao", "utilidades", "embalagem",
                  "tratamento", "agua", "vibracao", "temperatura", "disponibilidade", "manutencao",
                  "ultimo", "ultima", "ultimos", "ultimas", "meses", "semanas", "compare", "comparar"])
    return {w for w in vocab if len(w) >= 4}


VOCAB = _vocabulario()


def corrigir_digitacao(texto_norm: str) -> str:
    palavras = []
    for p in texto_norm.split():
        if (len(p) >= 5 and p not in VOCAB and p not in NAO_CORRIGIR and not re.search(r"\d", p)
                and not any(p.startswith(v) for v in VOCAB)):
            parecida = get_close_matches(p, VOCAB, n=1, cutoff=0.8)
            if parecida:
                p = parecida[0]
        palavras.append(p)
    return " ".join(palavras)


@dataclass
class Entendimento:
    original: str
    texto: str                                  # normalizado e corrigido
    tags: list[str] = field(default_factory=list)
    areas: list[str] = field(default_factory=list)
    tipos: list[str] = field(default_factory=list)
    criticidades: list[str] = field(default_factory=list)
    status: list[str] = field(default_factory=list)
    metricas: list[str] = field(default_factory=list)
    ordem: str | None = None
    n: int | None = None
    periodo: dict | None = None
    dimensao: str | None = None
    intencoes: set[str] = field(default_factory=set)
    usa_contexto: bool = False

    @property
    def filtros(self) -> dict:
        f = {}
        if self.areas:
            f["area"] = self.areas
        if self.tipos:
            f["tipo_equipamento"] = self.tipos
        if self.criticidades:
            f["criticidade"] = self.criticidades
        if self.status:
            f["classificacao_risco"] = self.status
        return f

    def tem(self, *intencoes: str) -> bool:
        return any(i in self.intencoes for i in intencoes)


def _contem(texto: str, expr: str) -> bool:
    if expr.startswith(" ") or expr.endswith(" "):
        return expr in f" {texto} "
    return re.search(r"\b" + re.escape(expr), texto) is not None


def extrair_tags(texto_norm: str, tags_conhecidas: list[str]) -> list[str]:
    encontrados = []
    for tag in tags_conhecidas:
        m = re.match(r"([a-z]+)[\s\-_]*(\d+)", normalizar(tag))
        if not m:
            continue
        padrao = r"\b" + m.group(1) + r"[\s\-_]?" + m.group(2) + r"\b"
        achado = re.search(padrao, texto_norm)
        if achado:
            encontrados.append((achado.start(), tag))
    return [t for _, t in sorted(encontrados)]


def _extrair_periodo(texto: str, data_ref: pd.Timestamp | None) -> dict | None:
    anos = re.findall(r"\b(20\d{2})\b", texto)
    if anos:
        ini, fim = min(anos), max(anos)
        return {"inicio": f"{ini}-01-01", "fim": f"{fim}-12-31", "rotulo": ini if ini == fim else f"{ini}–{fim}"}
    if data_ref is None or pd.isna(data_ref):
        return None
    m = re.search(r"ultim[oa]s (\d+|" + "|".join(NUMEROS_EXTENSO) + r") (meses|mes|dias|semanas|anos)\b", texto)
    if m:
        qtd = int(m.group(1)) if m.group(1).isdigit() else NUMEROS_EXTENSO[m.group(1)]
        unidade = m.group(2)
        delta = {"mes": pd.DateOffset(months=qtd), "meses": pd.DateOffset(months=qtd),
                 "dias": pd.DateOffset(days=qtd), "semanas": pd.DateOffset(weeks=qtd),
                 "anos": pd.DateOffset(years=qtd)}[unidade]
        return {"inicio": (data_ref - delta).strftime("%Y-%m-%d"), "fim": data_ref.strftime("%Y-%m-%d"),
                "rotulo": f"últimos {qtd} {unidade}"}
    relativos = {
        "ultimo mes": (pd.DateOffset(months=1), "último mês"),
        "ultimo trimestre": (pd.DateOffset(months=3), "último trimestre"),
        "ultimo semestre": (pd.DateOffset(months=6), "último semestre"),
        "ultimo ano": (pd.DateOffset(years=1), "último ano"),
        "ultimos 12 meses": (pd.DateOffset(years=1), "últimos 12 meses"),
    }
    for expr, (delta, rotulo) in relativos.items():
        if expr in texto:
            return {"inicio": (data_ref - delta).strftime("%Y-%m-%d"), "fim": data_ref.strftime("%Y-%m-%d"), "rotulo": rotulo}
    if "este ano" in texto or "esse ano" in texto or "neste ano" in texto:
        ano = data_ref.year
        return {"inicio": f"{ano}-01-01", "fim": f"{ano}-12-31", "rotulo": str(ano)}
    return None


def entender(pergunta: str, tags_conhecidas: list[str], areas: list[str], tipos: list[str],
             data_ref: pd.Timestamp | None = None) -> Entendimento:
    base = normalizar(pergunta)
    texto = corrigir_digitacao(base)
    e = Entendimento(original=pergunta, texto=texto)

    e.tags = extrair_tags(base, tags_conhecidas)

    for area in areas:
        a = normalizar(area)
        primeira = a.split()[0]
        if a in texto or (len(primeira) >= 6 and re.search(r"\b" + primeira, texto)):
            e.areas.append(area)

    for tipo in tipos:
        t = normalizar(tipo)
        if re.search(r"\b" + t + r"(s|es)?\b", texto):
            e.tipos.append(tipo)

    m = re.search(r"criticidade (alta|media|baixa)|(alta|media|baixa) criticidade", texto)
    if m:
        valor = (m.group(1) or m.group(2))
        e.criticidades.append({"alta": "Alta", "media": "Média", "baixa": "Baixa"}[valor])

    sem_criticidade = texto.replace("criticidade", "")
    if re.search(r"\bcritic[oa]s?\b", sem_criticidade) and "mais critic" not in texto:
        e.status.append("Crítico")
    if re.search(r"alto risco|risco alto", texto):
        e.status.append("Alto risco")
    if re.search(r"\b(em|status|classificad[oa]s? como|estao em) atencao\b", texto):
        e.status.append("Atenção")
    if re.search(r"\bnorma(l|is)\b", texto):
        e.status.append("Normal")

    restante = re.sub(r"alto risco|risco alto|em risco|riscos? (critico|alto)", " ", texto)
    for expr, metrica in EXPRESSOES_METRICAS:
        padrao = r"\b" + re.escape(expr) + r"\w*"
        if re.search(padrao, restante):
            if metrica not in e.metricas:
                e.metricas.append(metrica)
            restante = re.sub(padrao, " ", restante)

    # "gastamos com corretiva" / "custo da preventiva" -> métrica específica
    if "custo_total" in e.metricas:
        if "corretiv" in texto and "preventiv" not in texto:
            e.metricas[e.metricas.index("custo_total")] = "custo_corretiva"
        elif "preventiv" in texto and "corretiv" not in texto:
            e.metricas[e.metricas.index("custo_total")] = "custo_preventiva"

    for expr, ordem in PALAVRAS_ORDEM:
        if re.search(r"\b" + expr + r"\b", texto):
            e.ordem = ordem
            break

    texto_sem_tags = texto
    for tag in tags_conhecidas:
        mt = re.match(r"([a-z]+)[\s\-_]*(\d+)", normalizar(tag))
        if mt:
            texto_sem_tags = re.sub(r"\b" + mt.group(1) + r"[\s\-_]?" + mt.group(2) + r"\b", " ", texto_sem_tags)
    texto_sem_tags = re.sub(r"\b20\d{2}\b", " ", texto_sem_tags)
    texto_sem_tags = re.sub(r"ultim[oa]s \S+ (meses|mes|dias|semanas|anos)", " ", texto_sem_tags)
    numeros = [int(x) for x in re.findall(r"\b(\d{1,2})\b", texto_sem_tags) if 0 < int(x) <= 20]
    if numeros:
        e.n = numeros[0]
    else:
        for palavra, valor in NUMEROS_EXTENSO.items():
            if valor > 1 and re.search(r"\b(os|as|top) " + palavra + r"\b|\b" + palavra + r" (maiores|menores|piores|melhores|mais|menos)\b", texto):
                e.n = valor
                break

    e.periodo = _extrair_periodo(texto, data_ref)

    for chave, dim in [("area", "area"), ("setor", "area"), ("tipo", "tipo_equipamento"),
                       ("criticidade", "criticidade"), ("status", "classificacao_risco")]:
        if re.search(r"\b(por|cada|entre as|entre os) " + chave, texto):
            e.dimensao = dim
            break

    for intencao, exprs in INTENCOES.items():
        if any(_contem(texto, x) for x in exprs):
            e.intencoes.add(intencao)
    if e.dimensao:
        e.intencoes.add("agrupamento")

    e.usa_contexto = not e.tags and (
        any(re.search(r"\b" + p + r"\b", texto) for p in PRONOMES_CONTEXTO) or texto.startswith("e ")
    )
    return e
