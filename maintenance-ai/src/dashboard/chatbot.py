"""
src/dashboard/chatbot.py
===========================
Assistente de manutenção baseado em REGRAS (não é uma IA generativa —
não usa nenhuma API externa, chave ou serviço pago). Ele entende um
conjunto de perguntas frequentes sobre os dados já calculados pelo
pipeline (risco de falha, KPIs, alertas) e responde consultando as
tabelas do banco (equipamentos, indicadores, previsões, alertas,
histórico).

Como funciona:
  1. Normaliza o texto da pergunta (minúsculas, sem acentos).
  2. Tenta identificar um equipamento citado na pergunta (ex.: "P-101").
  3. Casa a pergunta contra um conjunto de padrões conhecidos (intents).
  4. Cada intent tem uma função que monta a resposta a partir dos
     DataFrames já carregados (nunca inventa números).

Se nenhum padrão for reconhecido, o bot explica o que sabe responder —
ele NUNCA inventa uma resposta para algo que não consegue calcular.

Todas as funções aqui recebem os dados já carregados (dict de
DataFrames), o que facilita testar sem precisar de banco de dados real.
"""

import re
import unicodedata
from datetime import datetime, timedelta

import pandas as pd

from config.settings import RISK_THRESHOLDS

# janelas de agendamento sugeridas por faixa de risco (regra
# administrativa simples, não é uma previsão exata do momento da falha)
JANELA_AGENDAMENTO_DIAS = {
    "Crítico": 0,        # imediato
    "Alto risco": 7,
    "Atenção": 21,
    "Normal": 60,
}

EXEMPLOS_PERGUNTAS = [
    "Quais máquinas precisam de atenção?",
    "Quais equipamentos estão em risco crítico?",
    "Qual o risco do P-101?",
    "Quando devo agendar a manutenção do M-201?",
    "Qual o MTBF do C-301?",
    "Quanto custou a manutenção este período?",
    "Quantas falhas tivemos?",
    "Me dê um relatório geral",
]


def _normalizar(texto: str) -> str:
    texto = texto.lower().strip()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto


def _extrair_equipamento(pergunta_normalizada: str, tags_conhecidas: list[str]) -> str | None:
    """Procura uma tag de equipamento na pergunta, tolerando variações
    como 'p101', 'p 101', 'P-101'."""
    for tag in tags_conhecidas:
        tag_normalizada = _normalizar(tag).replace("-", "")
        # remove separadores da pergunta para comparar
        pergunta_sem_separadores = re.sub(r"[\s\-]", "", pergunta_normalizada)
        if tag_normalizada in pergunta_sem_separadores:
            return tag
    return None


def _classificar_risco(pct: float) -> str:
    for label, (low, high) in RISK_THRESHOLDS.items():
        if low <= pct < high:
            return label
    return "Crítico"


def _previsoes_enriquecidas(dados: dict) -> pd.DataFrame:
    """A tabela 'previsoes' do banco guarda só o essencial (risco,
    classificação, fatores). Para responder perguntas sobre temperatura,
    vibração, área etc., enriquecemos com a leitura mais recente de
    'historico_manutencao' e o cadastro de 'equipamentos' — as mesmas
    fontes que as páginas do dashboard já usam.
    """
    prev = dados["previsoes"].copy()
    equip = dados["equipamentos"]
    hist = dados["historico"]

    if "area" not in prev.columns and len(equip) > 0:
        prev = prev.merge(equip, on="equipamento", how="left", suffixes=("", "_eq"))

    colunas_sensores = ["temperatura", "vibracao", "corrente", "pressao", "horas_operacao", "dias_desde_ultima_manutencao"]
    faltando = [c for c in colunas_sensores if c not in prev.columns]
    if faltando and len(hist) > 0 and "data" in hist.columns:
        ultimo = hist.sort_values("data").groupby("equipamento").tail(1)
        colunas_disponiveis = [c for c in faltando if c in ultimo.columns]
        if colunas_disponiveis:
            prev = prev.merge(ultimo[["equipamento"] + colunas_disponiveis], on="equipamento", how="left")

    return prev


def gerar_relatorio_executivo(dados: dict) -> str:
    """Monta um relatório executivo em texto simples a partir dos dados
    já calculados — mesma informação da página 'Visão Executiva', em
    formato de texto para ler no chat ou baixar em arquivo.
    """
    ind = dados["indicadores"]
    prev = dados["previsoes"]
    alertas = dados["alertas"]

    if len(ind) == 0:
        return "Ainda não há indicadores calculados. Rode o pipeline (python main.py) primeiro."

    linhas = []
    linhas.append(f"RELATÓRIO EXECUTIVO — MAINTENANCE AI")
    linhas.append(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    linhas.append("=" * 50)
    linhas.append(f"Equipamentos monitorados: {len(dados['equipamentos'])}")
    linhas.append(f"Disponibilidade média: {ind['disponibilidade_pct'].mean():.1f}%")
    if ind["mtbf_horas"].notna().any():
        linhas.append(f"MTBF médio: {ind['mtbf_horas'].dropna().mean():,.0f} horas")
    if ind["mttr_horas"].notna().any():
        linhas.append(f"MTTR médio: {ind['mttr_horas'].dropna().mean():,.1f} horas")
    linhas.append(f"Total de falhas registradas: {int(ind['numero_falhas'].sum())}")
    linhas.append(f"Custo total de manutenção: R$ {ind['custo_total'].sum():,.2f}")
    linhas.append(f"Downtime total: {ind['downtime_total_horas'].sum():,.1f} horas")
    linhas.append("")
    linhas.append("EQUIPAMENTOS EM RISCO (Alto risco ou Crítico):")
    criticos = prev[prev["classificacao_risco"].isin(["Crítico", "Alto risco"])].sort_values("risco_falha", ascending=False)
    if len(criticos) == 0:
        linhas.append("  Nenhum equipamento em risco alto ou crítico no momento.")
    else:
        for _, row in criticos.iterrows():
            linhas.append(f"  - {row['equipamento']}: {row['risco_falha']:.0f}% ({row['classificacao_risco']})")
    linhas.append("")
    linhas.append(f"ALERTAS ATIVOS: {len(alertas)}")
    for _, row in alertas.sort_values("prioridade", ascending=False).head(5).iterrows():
        linhas.append(f"  - [{row['nivel']}] {row['equipamento']} (prioridade {row['prioridade']:.0f})")

    return "\n".join(linhas)


def _fmt(row: pd.Series, coluna: str, formato: str = "{:.1f}") -> str:
    """Formata um valor com segurança: se a coluna não existir ou for
    nula (ex.: equipamento sem leitura histórica correspondente),
    devolve 'N/D' em vez de quebrar a resposta."""
    if coluna not in row or pd.isna(row[coluna]):
        return "N/D"
    return formato.format(row[coluna])


def _responder_lista_atencao(dados: dict) -> str:
    prev = _previsoes_enriquecidas(dados)
    alvo = prev[prev["classificacao_risco"].isin(["Atenção", "Alto risco", "Crítico"])].sort_values(
        "risco_falha", ascending=False
    )
    if len(alvo) == 0:
        return "Nenhuma máquina precisa de atenção agora — todas estão com risco Normal."

    linhas = ["Estas máquinas precisam de atenção, da mais urgente para a menos urgente:"]
    for _, row in alvo.iterrows():
        area = row["area"] if "area" in row and pd.notna(row["area"]) else "área não identificada"
        fatores = row["principais_fatores"] if "principais_fatores" in row and pd.notna(row["principais_fatores"]) else "não disponível"
        linhas.append(f"- {row['equipamento']} ({area}): {row['risco_falha']:.0f}% de risco — {row['classificacao_risco']}. Fatores: {fatores}")
    return "\n".join(linhas)


def _responder_status_equipamento(dados: dict, tag: str) -> str:
    prev = _previsoes_enriquecidas(dados)
    linha = prev[prev["equipamento"] == tag]
    if len(linha) == 0:
        return f"Não encontrei previsão para o equipamento '{tag}'. Verifique se a tag está correta."
    row = linha.iloc[0]
    fatores = row["principais_fatores"] if "principais_fatores" in row and pd.notna(row["principais_fatores"]) else "não disponível"
    return (
        f"{tag} está com risco de falha de {row['risco_falha']:.0f}% "
        f"({row['classificacao_risco']}).\n"
        f"Principais fatores: {fatores}.\n"
        f"Temperatura: {_fmt(row, 'temperatura')} | Vibração: {_fmt(row, 'vibracao', '{:.2f}')} | "
        f"Horas de operação: {_fmt(row, 'horas_operacao', '{:.0f}')} | "
        f"Dias desde a última manutenção: {_fmt(row, 'dias_desde_ultima_manutencao', '{:.0f}')}"
    )


def _responder_agendamento(dados: dict, tag: str) -> str:
    prev = dados["previsoes"]
    linha = prev[prev["equipamento"] == tag]
    if len(linha) == 0:
        return f"Não encontrei previsão para o equipamento '{tag}'. Verifique se a tag está correta."
    row = linha.iloc[0]
    classificacao = row["classificacao_risco"]
    dias = JANELA_AGENDAMENTO_DIAS.get(classificacao, 30)

    if classificacao == "Crítico":
        prazo_texto = "IMEDIATAMENTE — risco crítico de falha"
    else:
        data_sugerida = (datetime.now() + timedelta(days=dias)).strftime("%d/%m/%Y")
        prazo_texto = f"em até {dias} dias (até aproximadamente {data_sugerida})"

    return (
        f"Para {tag} (risco atual: {row['risco_falha']:.0f}%, {classificacao}), "
        f"recomendo agendar a manutenção {prazo_texto}.\n"
        f"Isso é uma regra administrativa baseada na faixa de risco, não uma previsão "
        f"exata do momento da falha — use como prioridade de agenda, não como garantia."
    )


def _responder_kpi_equipamento(dados: dict, tag: str) -> str:
    ind = dados["indicadores"]
    linha = ind[ind["equipamento"] == tag]
    if len(linha) == 0:
        return f"Não encontrei indicadores para o equipamento '{tag}'."
    row = linha.iloc[0]
    mtbf = f"{row['mtbf_horas']:,.0f} horas" if pd.notna(row["mtbf_horas"]) else "não calculável (poucas falhas)"
    mttr = f"{row['mttr_horas']:,.1f} horas" if pd.notna(row["mttr_horas"]) else "não calculável (sem falhas)"
    return (
        f"Indicadores de {tag}:\n"
        f"- MTBF: {mtbf}\n"
        f"- MTTR: {mttr}\n"
        f"- Disponibilidade: {row['disponibilidade_pct']:.1f}%\n"
        f"- Número de falhas: {int(row['numero_falhas'])}\n"
        f"- Custo total: R$ {row['custo_total']:,.2f}\n"
        f"- Downtime total: {row['downtime_total_horas']:,.1f} horas"
    )


def _responder_kpi_geral(dados: dict, pergunta_norm: str) -> str | None:
    ind = dados["indicadores"]
    if len(ind) == 0:
        return "Ainda não há indicadores calculados."

    if "custo" in pergunta_norm:
        return f"O custo total de manutenção de todos os equipamentos é R$ {ind['custo_total'].sum():,.2f}."
    if "quantas falhas" in pergunta_norm or "numero de falhas" in pergunta_norm or "total de falhas" in pergunta_norm:
        return f"Foram registradas {int(ind['numero_falhas'].sum())} falhas no total, entre todos os equipamentos."
    if "mtbf" in pergunta_norm:
        if ind["mtbf_horas"].notna().any():
            return f"O MTBF médio entre os equipamentos é de {ind['mtbf_horas'].dropna().mean():,.0f} horas."
        return "Não há falhas suficientes registradas para calcular o MTBF médio."
    if "mttr" in pergunta_norm:
        if ind["mttr_horas"].notna().any():
            return f"O MTTR médio entre os equipamentos é de {ind['mttr_horas'].dropna().mean():,.1f} horas."
        return "Não há falhas suficientes registradas para calcular o MTTR médio."
    if "disponibilidade" in pergunta_norm:
        return f"A disponibilidade média entre os equipamentos é de {ind['disponibilidade_pct'].mean():.1f}%."
    if "downtime" in pergunta_norm or "tempo parado" in pergunta_norm or "tempo de parada" in pergunta_norm:
        return f"O downtime total acumulado é de {ind['downtime_total_horas'].sum():,.1f} horas."
    return None


def _mensagem_ajuda() -> str:
    exemplos = "\n".join(f"- {p}" for p in EXEMPLOS_PERGUNTAS)
    return (
        "Não entendi a pergunta. Sou um assistente baseado em regras — só respondo "
        "perguntas sobre os dados já calculados pelo pipeline. Exemplos do que posso responder:\n"
        f"{exemplos}"
    )


def responder_pergunta(pergunta: str, dados: dict) -> str:
    """Ponto de entrada principal: recebe a pergunta em texto livre e o
    dict de DataFrames (equipamentos, historico, indicadores, previsoes,
    alertas) e retorna a resposta em texto.
    """
    if not pergunta or not pergunta.strip():
        return _mensagem_ajuda()

    norm = _normalizar(pergunta)
    tags_conhecidas = dados["equipamentos"]["equipamento"].tolist() if len(dados["equipamentos"]) > 0 else []
    tag = _extrair_equipamento(norm, tags_conhecidas)

    palavras_ajuda = ["ajuda", "o que voce pode", "o que voce faz", "help", "comandos"]
    if any(p in norm for p in palavras_ajuda):
        return _mensagem_ajuda()

    palavras_relatorio = ["relatorio", "resumo geral", "relatório", "visao geral", "visão geral"]
    if any(p in norm for p in palavras_relatorio) and not tag:
        return gerar_relatorio_executivo(dados)

    palavras_agendamento = ["quando", "agendar", "marcar", "programar"]
    if tag and any(p in norm for p in palavras_agendamento):
        return _responder_agendamento(dados, tag)

    palavras_kpi = ["mtbf", "mttr", "custo", "disponibilidade", "downtime", "falhas"]
    if tag and any(p in norm for p in palavras_kpi):
        return _responder_kpi_equipamento(dados, tag)

    palavras_status = ["risco", "status", "como esta", "saude", "situacao"]
    if tag and any(p in norm for p in palavras_status):
        return _responder_status_equipamento(dados, tag)

    if tag:
        # tag mencionada sem intenção clara -> devolve status geral dele
        return _responder_status_equipamento(dados, tag)

    palavras_atencao = ["atencao", "atenção", "risco", "critico", "crítico", "quais maquinas", "quais máquinas", "quais equipamentos", "precisam"]
    if any(p in norm for p in palavras_atencao):
        return _responder_lista_atencao(dados)

    resposta_kpi_geral = _responder_kpi_geral(dados, norm)
    if resposta_kpi_geral:
        return resposta_kpi_geral

    return _mensagem_ajuda()
