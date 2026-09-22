"""
src/features/build_features.py
=================================
Feature engineering para o modelo de risco de falha.

REGRA DE OURO (anti data leakage): toda feature aqui precisa responder
"sim" à pergunta: essa informação estaria disponível ANTES da falha
acontecer?

Por isso, features como tempo_parada, custo_manutencao e componente
(que só existem DEPOIS que a falha ocorreu) NUNCA são usadas como
entrada do modelo — elas continuam no dataset apenas como informação
histórica/de indicadores, não como feature de previsão.

Entrada:  data/processed/manutencao_processada.csv
Saída:    data/processed/manutencao_features.csv
"""

import pandas as pd

from config.settings import FEATURES_DATA_FILE, PROCESSED_DATA_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Features que representam CONSEQUÊNCIA de uma falha, não condição prévia.
# Documentado aqui explicitamente para nunca serem usadas no treino do modelo.
LEAKAGE_COLUMNS = ["tempo_parada", "custo_manutencao", "componente", "tipo_manutencao"]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["data"] = pd.to_datetime(df["data"])
    df = df.sort_values(["equipamento", "data"]).reset_index(drop=True)

    # --- combinação temperatura x vibração (efeito conjunto de degradação) ---
    # normalizada por equipamento para não misturar escalas de tipos diferentes
    df["temp_vibracao_combinada"] = (
        (df["temperatura"] - df.groupby("equipamento")["temperatura"].transform("mean"))
        / df.groupby("equipamento")["temperatura"].transform("std").replace(0, 1)
    ) + (
        (df["vibracao"] - df.groupby("equipamento")["vibracao"].transform("mean"))
        / df.groupby("equipamento")["vibracao"].transform("std").replace(0, 1)
    )

    # --- uso acumulado normalizado (0 a 1 dentro de cada equipamento) ---
    max_horas = df.groupby("equipamento")["horas_operacao"].transform("max").replace(0, 1)
    df["uso_acumulado_normalizado"] = df["horas_operacao"] / max_horas

    # --- tendência de temperatura e vibração (variação frente à leitura
    #     anterior DO MESMO equipamento — só olha para trás, sem leakage) ---
    df["tendencia_temperatura"] = df.groupby("equipamento")["temperatura"].diff().fillna(0)
    df["tendencia_vibracao"] = df.groupby("equipamento")["vibracao"].diff().fillna(0)

    # --- condição relativa ao comportamento normal do próprio equipamento ---
    # (quantos desvios-padrão acima da média histórica do equipamento)
    for col in ["temperatura", "vibracao", "corrente", "pressao"]:
        media = df.groupby("equipamento")[col].transform("mean")
        desvio = df.groupby("equipamento")[col].transform("std").replace(0, 1)
        df[f"{col}_desvio_padrao_equip"] = (df[col] - media) / desvio

    logger.info(f"Features criadas. Colunas de leakage marcadas (não usar no treino): {LEAKAGE_COLUMNS}")
    return df


def main() -> None:
    if not PROCESSED_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dados processados não encontrados em {PROCESSED_DATA_FILE}. "
            "Rode primeiro: python -m src.preprocessing.clean_data"
        )
    df = pd.read_csv(PROCESSED_DATA_FILE)
    logger.info(f"Registros carregados para feature engineering: {len(df)}")

    df_features = build_features(df)

    df_features.to_csv(FEATURES_DATA_FILE, index=False, encoding="utf-8")
    logger.info(f"Registros com features: {len(df_features)}")
    logger.info(f"Colunas totais: {df_features.shape[1]}")
    logger.info(f"Arquivo salvo em: {FEATURES_DATA_FILE}")


if __name__ == "__main__":
    main()
