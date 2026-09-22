"""
src/prediction/alerts.py
===========================
Gera alertas a partir das previsões de risco de falha.

IMPORTANTE — dois conceitos DIFERENTES que não devem ser confundidos:
  - risco_falha (0-100%): probabilidade estimada pelo MODELO de que o
    equipamento falhe. É uma medida estatística.
  - criticidade (Baixa/Média/Alta): importância OPERACIONAL do
    equipamento para a planta (definida por engenharia, não pelo modelo).

O NÍVEL do alerta (CRÍTICO/ALTO/ATENÇÃO) é baseado SOMENTE no risco_falha.
A PRIORIDADE de atendimento combina risco_falha com a criticidade, para
ajudar a decidir "o que atender primeiro" — mas sem misturar os dois
conceitos na mesma métrica de risco do modelo.

Saída: data/processed/alertas.csv
"""

import pandas as pd

from config.settings import ALERTS_FILE, PREDICTIONS_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)

CRITICIDADE_PESO = {"Baixa": 5, "Média": 15, "Alta": 30}

NIVEL_POR_RISCO = [
    (80, 101, "CRÍTICO"),
    (60, 80, "ALTO"),
    (30, 60, "ATENÇÃO"),
]


def nivel_do_alerta(risco: float) -> str | None:
    for low, high, nivel in NIVEL_POR_RISCO:
        if low <= risco < high:
            return nivel
    return None  # risco < 30 -> não gera alerta


def calcular_prioridade(risco: float, criticidade: str) -> float:
    """prioridade = risco_falha + peso da criticidade operacional.
    Fórmula simples e documentada — não é um cálculo probabilístico, é
    uma regra administrativa para ordenar a fila de atendimento.
    """
    return round(risco + CRITICIDADE_PESO.get(criticidade, 0), 2)


def generate_alerts(df_previsoes: pd.DataFrame) -> pd.DataFrame:
    alertas = []
    for _, row in df_previsoes.iterrows():
        nivel = nivel_do_alerta(row["risco_falha"])
        if nivel is None:
            continue
        prioridade = calcular_prioridade(row["risco_falha"], row["criticidade"])
        mensagem = (
            f"Equipamento {row['equipamento']} ({row['area']}) com risco de falha "
            f"{row['risco_falha']:.0f}% — nível {nivel}. "
            f"Principais fatores: {row['principais_fatores']}."
        )
        alertas.append({
            "equipamento": row["equipamento"],
            "nivel": nivel,
            "prioridade": prioridade,
            "risco_falha": row["risco_falha"],
            "criticidade": row["criticidade"],
            "mensagem": mensagem,
        })

    df_alertas = pd.DataFrame(alertas)
    if len(df_alertas) > 0:
        df_alertas = df_alertas.sort_values("prioridade", ascending=False).reset_index(drop=True)
    return df_alertas


def main() -> None:
    if not PREDICTIONS_FILE.exists():
        raise FileNotFoundError(
            f"Previsões não encontradas em {PREDICTIONS_FILE}. "
            "Rode primeiro: python -m src.prediction.predict_risk"
        )
    df_previsoes = pd.read_csv(PREDICTIONS_FILE)
    df_alertas = generate_alerts(df_previsoes)

    ALERTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    df_alertas.to_csv(ALERTS_FILE, index=False, encoding="utf-8")

    logger.info(f"Alertas gerados: {len(df_alertas)} de {len(df_previsoes)} equipamentos monitorados.")
    for _, row in df_alertas.iterrows():
        logger.info(f"[{row['nivel']}] {row['equipamento']} — prioridade {row['prioridade']}")
    logger.info(f"Arquivo salvo em: {ALERTS_FILE}")


if __name__ == "__main__":
    main()
