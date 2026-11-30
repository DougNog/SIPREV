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

from config.settings import FEATURES_DATA_FILE, HORAS_REFERENCIA_USO, MESES_REFERENCIA_TIPO, PROCESSED_DATA_FILE
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Features que representam CONSEQUÊNCIA de uma falha, não condição prévia.
# Documentado aqui explicitamente para nunca serem usadas no treino do modelo.
LEAKAGE_COLUMNS = ["tempo_parada", "custo_manutencao", "componente", "tipo_manutencao"]


def _desvios_do_passado(df: pd.DataFrame, col: str) -> pd.Series:
    """Quantos desvios-padrão a leitura está acima da média das leituras
    ANTERIORES do mesmo equipamento. Usar a média de todo o histórico
    misturaria dados futuros (leakage). Sem histórico suficiente -> 0."""
    grupo = df.groupby("equipamento")[col]
    media = grupo.transform(lambda s: s.expanding().mean().shift())
    desvio = grupo.transform(lambda s: s.expanding().std().shift())
    return ((df[col] - media) / desvio.where(desvio > 0)).fillna(0)


def _desvios_do_tipo(df: pd.DataFrame, col: str) -> pd.Series:
    """Quantos desvios-padrão a leitura está acima da faixa normal do TIPO
    de equipamento. A faixa normal usa só leituras ANTERIORES do tipo e fica
    congelada ao fim do período de referência (os primeiros meses), para o
    desgaste acumulado depois não ir "puxando" a referência junto."""
    ordenado = df.sort_values("data")
    grupo = ordenado.groupby("tipo_equipamento")[col]
    media = grupo.transform(lambda s: s.expanding().mean().shift())
    desvio = grupo.transform(lambda s: s.expanding().std().shift())
    fim_referencia = ordenado["data"].min() + pd.DateOffset(months=MESES_REFERENCIA_TIPO)
    na_referencia = ordenado["data"] < fim_referencia
    tipos = ordenado["tipo_equipamento"]
    media = media.where(na_referencia).groupby(tipos).ffill()
    desvio = desvio.where(na_referencia).groupby(tipos).ffill()
    z = ((ordenado[col] - media) / desvio.where(desvio > 0)).fillna(0)
    return z.reindex(df.index)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["data"] = pd.to_datetime(df["data"])
    df = df.sort_values(["equipamento", "data"]).reset_index(drop=True)

    # --- condição relativa ao comportamento ANTERIOR do próprio equipamento ---
    # (normalizada por equipamento para não misturar escalas de tipos diferentes)
    for col in ["temperatura", "vibracao", "corrente", "pressao"]:
        df[f"{col}_desvio_padrao_equip"] = _desvios_do_passado(df, col)

    # --- condição relativa à faixa normal do TIPO de equipamento (usada no modelo) ---
    for col in ["vibracao", "temperatura"]:
        df[f"{col}_vs_tipo"] = _desvios_do_tipo(df, col)

    # --- combinação temperatura x vibração (efeito conjunto de degradação) ---
    df["temp_vibracao_combinada"] = df["temperatura_desvio_padrao_equip"] + df["vibracao_desvio_padrao_equip"]

    # --- uso acumulado normalizado (0 a 1) pela vida útil de referência ---
    df["uso_acumulado_normalizado"] = (df["horas_operacao"] / HORAS_REFERENCIA_USO).clip(0, 1)

    # --- tendência de temperatura e vibração (variação frente à leitura
    #     anterior DO MESMO equipamento — só olha para trás, sem leakage) ---
    df["tendencia_temperatura"] = df.groupby("equipamento")["temperatura"].diff().fillna(0)
    df["tendencia_vibracao"] = df.groupby("equipamento")["vibracao"].diff().fillna(0)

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
