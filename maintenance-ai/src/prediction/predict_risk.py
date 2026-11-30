"""
src/prediction/predict_risk.py
=================================
Usa o modelo treinado para estimar a probabilidade de falha (risco, em %)
de cada equipamento a partir do registro mais recente disponível.

Carrega automaticamente o modelo de MAIOR versão em models/.

Saída: data/processed/previsoes_equipamentos.csv
"""

import json
from pathlib import Path

import joblib
import pandas as pd

from config.settings import (
    FEATURES_DATA_FILE,
    MODEL_FEATURES,
    MODELS_DIR,
    PREDICTIONS_FILE,
    RISK_THRESHOLDS,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_latest_model_path() -> Path:
    modelos = sorted(
        MODELS_DIR.glob("modelo_falha_v*.pkl"),
        key=lambda p: int(p.stem.replace("modelo_falha_v", "")),
    )
    if not modelos:
        raise FileNotFoundError(
            f"Nenhum modelo encontrado em {MODELS_DIR}. Rode primeiro: python -m src.model.train_model"
        )
    return modelos[-1]


def metadados_modelo_em_uso() -> dict | None:
    """Metadados do modelo que as previsões usam de fato (o .pkl mais recente).

    Não basta pegar o _metadata.json mais recente: ele pode ter vindo de
    outra máquina pelo Git, sem o .pkl correspondente.
    """
    try:
        caminho = get_latest_model_path()
    except FileNotFoundError:
        return None
    meta_path = Path(str(caminho).replace(".pkl", "_metadata.json"))
    if not meta_path.exists():
        return None
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    meta["arquivo_modelo"] = str(caminho)
    return meta


def classify_risk(pct: float) -> str:
    for label, (low, high) in RISK_THRESHOLDS.items():
        if low <= pct < high:
            return label
    return "Crítico"


def get_top_factors(row: pd.Series, feature_importance: dict, top_n: int = 3) -> str:
    """Retorna as features mais importantes do modelo que estão elevadas
    (acima da média do próprio equipamento) para este registro — usado
    para explicar o risco (ETAPA de interpretabilidade).
    """
    desvio_cols = {
        "temperatura": "temperatura_desvio_padrao_equip",
        "vibracao": "vibracao_desvio_padrao_equip",
        "corrente": "corrente_desvio_padrao_equip",
        "pressao": "pressao_desvio_padrao_equip",
    }
    candidatos = []
    for feature, importancia in feature_importance.items():
        if feature.endswith("_vs_tipo"):
            # já é o desvio vs. a faixa normal do tipo; reporta o nome do sensor
            # ("vibracao"), que é o que ações e textos do painel conhecem
            elevado = feature in row and row[feature] is not None and row[feature] > 0.5
            feature = feature.removesuffix("_vs_tipo")
        else:
            desvio_col = desvio_cols.get(feature)
            elevado = desvio_col in row and row[desvio_col] is not None and row[desvio_col] > 0.5
        candidatos.append((feature, importancia, elevado))

    # prioriza features importantes E elevadas; completa com as mais importantes
    elevados = [c for c in candidatos if c[2]]
    elevados.sort(key=lambda x: x[1], reverse=True)
    restantes = [c for c in candidatos if not c[2]]
    restantes.sort(key=lambda x: x[1], reverse=True)
    ordenados = elevados + restantes

    return "; ".join(f[0] for f in ordenados[:top_n])


def main() -> None:
    if not FEATURES_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset com features não encontrado em {FEATURES_DATA_FILE}. "
            "Rode primeiro: python -m src.features.build_features"
        )

    df = pd.read_csv(FEATURES_DATA_FILE)
    df["data"] = pd.to_datetime(df["data"])

    model_path = get_latest_model_path()
    metadata_path = Path(str(model_path).replace(".pkl", "_metadata.json"))
    model = joblib.load(model_path)
    with open(metadata_path, encoding="utf-8") as f:
        metadata = json.load(f)
    logger.info(f"Modelo carregado: {model_path.name} (algoritmo: {metadata['algoritmo']}, versão: {metadata['versao']})")

    # pega o registro MAIS RECENTE de cada equipamento — é o estado atual
    ultimo_registro = (
        df.sort_values("data")
        .groupby("equipamento")
        .tail(1)
        .reset_index(drop=True)
    )
    logger.info(f"Gerando previsões para {len(ultimo_registro)} equipamentos.")

    X = ultimo_registro[MODEL_FEATURES]
    probabilidades = model.predict_proba(X)[:, 1]
    ultimo_registro["risco_falha"] = (probabilidades * 100).round(2)
    ultimo_registro["classificacao_risco"] = ultimo_registro["risco_falha"].apply(classify_risk)

    feature_importance = {}
    if hasattr(model, "feature_importances_"):
        feature_importance = dict(zip(MODEL_FEATURES, model.feature_importances_))

    ultimo_registro["principais_fatores"] = ultimo_registro.apply(
        lambda row: get_top_factors(row, feature_importance), axis=1
    )

    colunas_saida = [
        "equipamento", "data", "area", "tipo_equipamento", "criticidade",
        "risco_falha", "classificacao_risco", "principais_fatores",
        "temperatura", "vibracao", "corrente", "pressao",
        "horas_operacao", "dias_desde_ultima_manutencao", "numero_falhas_anteriores",
    ]
    saida = ultimo_registro[colunas_saida].sort_values("risco_falha", ascending=False).reset_index(drop=True)

    PREDICTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    saida.to_csv(PREDICTIONS_FILE, index=False, encoding="utf-8")

    logger.info("===== RANKING DE RISCO =====")
    for _, row in saida.iterrows():
        logger.info(f"{row['equipamento']} — {row['risco_falha']:.0f}% ({row['classificacao_risco']})")
    logger.info(f"Arquivo salvo em: {PREDICTIONS_FILE}")


if __name__ == "__main__":
    main()
